"""
cli/commands.py
All CLI subcommand handlers.
Each function:
  1. Calls service layer
  2. Catches typed exceptions
  3. Delegates display to utils/display.py
  4. Exits with code 0 (success) or 1 (error)

No business logic here. No SQL here.
"""

import sys
from src.services import leave_service as svc
from src.models.exceptions import LeaveSystemError
from src.utils import display as d


def cmd_employees(args) -> None:
    """List all employees with their IDs and roles."""
    d.header("All Employees")
    employees = svc.list_employees()
    d.print_employees_table(employees)


def cmd_submit(args) -> None:
    """Submit a new leave request."""
    try:
        result = svc.submit_leave(
            employee_id=args.employee_id,
            leave_type=args.leave_type,
            start_date=args.start,
            end_date=args.end,
            reason=args.reason,
        )
        d.success(
            f"Leave request #{result['request_id']} submitted successfully!\n"
            f"   Employee  : {result['employee']}\n"
            f"   Type      : {result['leave_type'].upper()}\n"
            f"   Period    : {result['start']} → {result['end']}\n"
            f"   Days      : {result['days']} working day(s)\n"
            f"   Remaining : {result['remaining']} {result['leave_type']} day(s) left"
        )
    except LeaveSystemError as e:
        d.error(str(e))
        sys.exit(1)


def cmd_view(args) -> None:
    """View leave requests for an employee."""
    try:
        requests = svc.get_my_requests(args.employee_id)
        d.header(f"Leave Requests — Employee #{args.employee_id}")
        d.print_requests_table(requests)
    except LeaveSystemError as e:
        d.error(str(e))
        sys.exit(1)


def cmd_balance(args) -> None:
    """Check leave balance for an employee."""
    try:
        emp     = svc.get_employee(args.employee_id)
        balance = svc.get_balance(args.employee_id)
        d.print_balance_table(balance, emp["name"])
    except LeaveSystemError as e:
        d.error(str(e))
        sys.exit(1)


def cmd_cancel(args) -> None:
    """Cancel a PENDING leave request."""
    try:
        result = svc.cancel_leave(
            employee_id=args.employee_id,
            request_id=args.request_id,
        )
        d.success(
            f"Request #{result['request_id']} cancelled. "
            f"{result['refunded_days']} day(s) refunded to your balance."
        )
    except LeaveSystemError as e:
        d.error(str(e))
        sys.exit(1)


def cmd_approve(args) -> None:
    """Approve a PENDING leave request (manager only)."""
    try:
        result = svc.approve_leave(
            manager_id=args.manager_id,
            request_id=args.request_id,
        )
        d.success(
            f"Request #{result['request_id']} APPROVED by {result['actioned_by']}."
        )
    except LeaveSystemError as e:
        d.error(str(e))
        sys.exit(1)


def cmd_reject(args) -> None:
    """Reject a PENDING leave request (manager only)."""
    try:
        result = svc.reject_leave(
            manager_id=args.manager_id,
            request_id=args.request_id,
        )
        d.success(
            f"Request #{result['request_id']} REJECTED by {result['actioned_by']}. "
            f"Balance refunded."
        )
    except LeaveSystemError as e:
        d.error(str(e))
        sys.exit(1)


def cmd_pending(args) -> None:
    """List all PENDING requests (manager view)."""
    requests = svc.get_pending_requests()
    d.header("Pending Leave Requests")
    d.print_requests_table(requests, show_employee=True)
