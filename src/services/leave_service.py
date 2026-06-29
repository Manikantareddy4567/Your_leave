"""
services/leave_service.py
Business logic layer. This is where ALL rules are enforced.
- Validates inputs
- Checks balances and overlaps
- Orchestrates DB operations
- Raises typed exceptions; never returns error strings

Depends on: db.repository, utils.date_utils
Does NOT depend on: CLI, display, argparse
"""

from typing import Optional
from src.db import repository as repo
from src.utils.date_utils import validate_date_range, get_year
from src.models.exceptions import (
    EmployeeNotFoundError,
    RequestNotFoundError,
    InsufficientBalanceError,
    OverlappingLeaveError,
    UnauthorizedActionError,
    InvalidStatusTransitionError,
)

VALID_LEAVE_TYPES = ("casual", "sick", "annual")


# ── Employee ─────────────────────────────────────────────────────

def get_employee(employee_id: int) -> dict:
    emp = repo.get_employee(employee_id)
    if not emp:
        raise EmployeeNotFoundError(employee_id)
    return emp


def list_employees() -> list[dict]:
    return repo.get_all_employees()


# ── Submit Leave ─────────────────────────────────────────────────

def submit_leave(
    employee_id: int,
    leave_type: str,
    start_date: str,
    end_date: str,
    reason: str,
) -> dict:
    """
    Submit a new leave request.
    Returns the created request summary dict.
    """
    # 1. Employee must exist
    emp = get_employee(employee_id)

    # 2. Leave type valid
    if leave_type not in VALID_LEAVE_TYPES:
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError(
            f"Invalid leave type '{leave_type}'. Choose: {', '.join(VALID_LEAVE_TYPES)}"
        )

    # 3. Date validation + working day count
    start, end, days = validate_date_range(start_date, end_date)
    year = start.year

    # 4. Check for overlapping active requests
    overlaps = repo.get_overlapping_requests(employee_id, str(start), str(end))
    if overlaps:
        ov = overlaps[0]
        raise OverlappingLeaveError(ov["id"], ov["start_date"], ov["end_date"])

    # 5. Check leave balance
    balance = repo.ensure_balance(employee_id, year)
    total_col = f"{leave_type}_total"
    used_col  = f"{leave_type}_used"
    available = balance[total_col] - balance[used_col]

    if days > available:
        raise InsufficientBalanceError(leave_type, days, available)

    # 6. Create request record
    request_id = repo.create_request(
        employee_id, leave_type,
        str(start), str(end),
        days, reason
    )

    # 7. Deduct from balance immediately (PENDING deducts, refunded if rejected/cancelled)
    repo.deduct_balance(employee_id, year, leave_type, days)

    return {
        "request_id": request_id,
        "employee": emp["name"],
        "leave_type": leave_type,
        "start": str(start),
        "end": str(end),
        "days": days,
        "remaining": available - days,
    }


# ── View Requests ─────────────────────────────────────────────────

def get_my_requests(employee_id: int) -> list[dict]:
    get_employee(employee_id)   # validates existence
    return repo.get_requests_by_employee(employee_id)


def get_pending_requests() -> list[dict]:
    return repo.get_pending_requests()


# ── Balance ──────────────────────────────────────────────────────

def get_balance(employee_id: int) -> dict:
    from datetime import date
    get_employee(employee_id)
    year = date.today().year
    return repo.ensure_balance(employee_id, year)


# ── Cancel ───────────────────────────────────────────────────────

def cancel_leave(employee_id: int, request_id: int) -> dict:
    """Employee cancels their own PENDING request."""
    get_employee(employee_id)

    req = repo.get_request(request_id)
    if not req:
        raise RequestNotFoundError(request_id)

    if req["employee_id"] != employee_id:
        raise UnauthorizedActionError(
            f"Request #{request_id} does not belong to you."
        )

    if req["status"] != "PENDING":
        raise InvalidStatusTransitionError(req["status"], "CANCELLED")

    repo.update_request_status(request_id, "CANCELLED")
    # Refund balance
    repo.restore_balance(
        employee_id,
        get_year(req["start_date"]),
        req["leave_type"],
        req["days"]
    )

    return {"request_id": request_id, "refunded_days": req["days"]}


# ── Approve / Reject ─────────────────────────────────────────────

def _manager_action(manager_id: int, request_id: int, action: str) -> dict:
    manager = get_employee(manager_id)
    if manager["role"] != "manager":
        raise UnauthorizedActionError(
            f"Employee #{manager_id} does not have manager privileges."
        )

    req = repo.get_request(request_id)
    if not req:
        raise RequestNotFoundError(request_id)

    if req["status"] != "PENDING":
        raise InvalidStatusTransitionError(req["status"], action)

    repo.update_request_status(request_id, action, approved_by=manager_id)

    # If rejected, refund the balance that was deducted on submit
    if action == "REJECTED":
        repo.restore_balance(
            req["employee_id"],
            get_year(req["start_date"]),
            req["leave_type"],
            req["days"]
        )

    return {
        "request_id": request_id,
        "new_status": action,
        "actioned_by": manager["name"],
        "refunded": action == "REJECTED",
    }


def approve_leave(manager_id: int, request_id: int) -> dict:
    return _manager_action(manager_id, request_id, "APPROVED")


def reject_leave(manager_id: int, request_id: int) -> dict:
    return _manager_action(manager_id, request_id, "REJECTED")


# ── Employee Profile Management (CRUD) ───────────────────────────

def _verify_manager(manager_id: int) -> None:
    manager = get_employee(manager_id)
    if manager["role"] != "manager":
        from src.models.exceptions import UnauthorizedActionError
        raise UnauthorizedActionError(
            f"Employee #{manager_id} does not have manager privileges."
        )


def create_employee(manager_id: int, name: str, email: str, department: str, role: str, password: Optional[str] = None) -> dict:
    _verify_manager(manager_id)
    
    # Validate inputs
    name = name.strip()
    email = email.strip().lower()
    department = department.strip()
    role = role.strip().lower()

    if not name or not email or not department:
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError("Name, email, and department are required.")

    if "@" not in email or "." not in email:
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError("Invalid email format.")

    if role not in ("employee", "manager"):
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError("Role must be 'employee' or 'manager'.")

    # Check duplicate email
    existing = repo.get_employee_by_email(email)
    if existing:
        from src.models.exceptions import DuplicateEmailError
        raise DuplicateEmailError(email)

    # Hash password
    if not password:
        password = "password123"
    from src.services.auth_service import hash_password
    pwd_hash = hash_password(password)

    emp_id = repo.create_employee(name, email, department, role, pwd_hash)
    return {
        "id": emp_id,
        "name": name,
        "email": email,
        "department": department,
        "role": role
    }


def update_employee(manager_id: int, employee_id: int, name: str, email: str, department: str, role: str, password: Optional[str] = None) -> dict:
    _verify_manager(manager_id)
    
    # Validate employee exists
    get_employee(employee_id)

    name = name.strip()
    email = email.strip().lower()
    department = department.strip()
    role = role.strip().lower()

    if not name or not email or not department:
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError("Name, email, and department are required.")

    if "@" not in email or "." not in email:
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError("Invalid email format.")

    if role not in ("employee", "manager"):
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError("Role must be 'employee' or 'manager'.")

    # Check duplicate email for OTHER employees
    existing = repo.get_employee_by_email(email)
    if existing and existing["id"] != employee_id:
        from src.models.exceptions import DuplicateEmailError
        raise DuplicateEmailError(email)

    pwd_hash = None
    if password:
        from src.services.auth_service import hash_password
        pwd_hash = hash_password(password)

    repo.update_employee(employee_id, name, email, department, role, pwd_hash)
    return {
        "id": employee_id,
        "name": name,
        "email": email,
        "department": department,
        "role": role
    }


def delete_employee(manager_id: int, employee_id: int) -> dict:
    _verify_manager(manager_id)
    
    if manager_id == employee_id:
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError("You cannot delete your own profile.")

    # Validate employee exists
    emp = get_employee(employee_id)
    
    # Enforce that we don't delete the last manager
    if emp["role"] == "manager":
        all_emps = repo.get_all_employees()
        managers = [e for e in all_emps if e["role"] == "manager"]
        if len(managers) <= 1:
            from src.models.exceptions import LeaveSystemError
            raise LeaveSystemError("Cannot delete the last manager in the system.")

    repo.delete_employee(employee_id)
    return {"id": employee_id, "deleted": True}


def change_password(employee_id: int, current_password: str, new_password: str) -> dict:
    # Validate employee exists
    emp = get_employee(employee_id)
    
    current_password = current_password.strip()
    new_password = new_password.strip()
    
    if not current_password or not new_password:
        from src.models.exceptions import LeaveSystemError
        raise LeaveSystemError("Current password and new password are required.")
        
    # Verify current password matches
    from src.services.auth_service import hash_password
    curr_hash = hash_password(current_password)
    
    # Query current details (which has password_hash)
    db_emp = repo.get_employee_by_email(emp["email"])
    if not db_emp or db_emp["password_hash"] != curr_hash:
        from src.models.exceptions import AuthenticationError
        raise AuthenticationError("Incorrect current password.")
        
    # Hash new password and update
    new_hash = hash_password(new_password)
    repo.update_password(employee_id, new_hash)
    return {"id": employee_id, "success": True}

