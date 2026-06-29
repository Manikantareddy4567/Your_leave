"""
models/exceptions.py
Custom exception hierarchy.
Services raise these; CLI catches and formats them for the user.
Never raises generic Exception — always a typed error.
"""


class LeaveSystemError(Exception):
    """Base exception for all leave system errors."""
    pass


class EmployeeNotFoundError(LeaveSystemError):
    def __init__(self, employee_id: int):
        super().__init__(f"Employee with ID {employee_id} not found.")
        self.employee_id = employee_id


class RequestNotFoundError(LeaveSystemError):
    def __init__(self, request_id: int):
        super().__init__(f"Leave request with ID {request_id} not found.")
        self.request_id = request_id


class InsufficientBalanceError(LeaveSystemError):
    def __init__(self, leave_type: str, requested: int, available: int):
        super().__init__(
            f"Insufficient {leave_type} leave balance. "
            f"Requested: {requested} day(s), Available: {available} day(s)."
        )


class OverlappingLeaveError(LeaveSystemError):
    def __init__(self, existing_id: int, start: str, end: str):
        super().__init__(
            f"Leave overlap detected with request #{existing_id} "
            f"({start} → {end}). Cancel or modify the existing request first."
        )


class InvalidDateRangeError(LeaveSystemError):
    def __init__(self, message: str):
        super().__init__(message)


class UnauthorizedActionError(LeaveSystemError):
    def __init__(self, message: str):
        super().__init__(message)


class InvalidStatusTransitionError(LeaveSystemError):
    def __init__(self, current: str, target: str):
        super().__init__(
            f"Cannot transition from '{current}' to '{target}'. "
            f"Only PENDING requests can be actioned."
        )


class DuplicateEmailError(LeaveSystemError):
    def __init__(self, email: str):
        super().__init__(f"Email '{email}' is already in use by another employee.")
        self.email = email


class AuthenticationError(LeaveSystemError):
    def __init__(self, message: str = "Invalid email or password."):
        super().__init__(message)

