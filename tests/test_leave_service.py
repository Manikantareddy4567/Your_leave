"""
tests/test_leave_service.py
Unit tests for service layer and date utilities.
Uses a temp in-memory DB to isolate each test.
"""

import os
import sys
import tempfile
import unittest
from datetime import date, timedelta

# Point DB to a temp file before importing anything
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
os.environ["LEAVE_DB_PATH"] = _tmp.name
_tmp.close()

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.db.schema import init_db
from src.utils.date_utils import count_working_days, validate_date_range
from src.models.exceptions import (
    EmployeeNotFoundError,
    InsufficientBalanceError,
    OverlappingLeaveError,
    InvalidDateRangeError,
    UnauthorizedActionError,
    InvalidStatusTransitionError,
)
from src.services import leave_service as svc


def future(days: int) -> str:
    return str(date.today() + timedelta(days=days))


class TestDateUtils(unittest.TestCase):

    def test_count_working_days_excludes_weekends(self):
        # A known Mon→Fri span = 5 working days
        monday = date(2025, 7, 7)
        friday = date(2025, 7, 11)
        self.assertEqual(count_working_days(monday, friday), 5)

    def test_count_working_days_single_day(self):
        monday = date(2025, 7, 7)
        self.assertEqual(count_working_days(monday, monday), 1)

    def test_count_working_days_weekend_only(self):
        saturday = date(2025, 7, 12)
        sunday   = date(2025, 7, 13)
        self.assertEqual(count_working_days(saturday, sunday), 0)

    def test_validate_rejects_past_date(self):
        yesterday = str(date.today() - timedelta(days=1))
        with self.assertRaises(InvalidDateRangeError):
            validate_date_range(yesterday, yesterday)

    def test_validate_rejects_end_before_start(self):
        with self.assertRaises(InvalidDateRangeError):
            validate_date_range(future(5), future(3))

    def test_validate_rejects_weekend_only_range(self):
        # Next Saturday and Sunday
        today = date.today()
        days_ahead = (5 - today.weekday()) % 7
        saturday = str(today + timedelta(days=days_ahead if days_ahead else 7))
        sunday   = str(date.fromisoformat(saturday) + timedelta(days=1))
        with self.assertRaises(InvalidDateRangeError):
            validate_date_range(saturday, sunday)


class TestLeaveService(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        init_db()   # Creates tables + seed employees

    def test_list_employees_returns_seeded_data(self):
        employees = svc.list_employees()
        self.assertGreaterEqual(len(employees), 3)

    def test_get_employee_raises_for_unknown_id(self):
        with self.assertRaises(EmployeeNotFoundError):
            svc.get_employee(9999)

    def test_submit_leave_success(self):
        result = svc.submit_leave(
            employee_id=2,
            leave_type="casual",
            start_date=future(5),
            end_date=future(7),
            reason="Test leave",
        )
        self.assertIn("request_id", result)
        self.assertGreater(result["days"], 0)

    def test_submit_leave_invalid_employee(self):
        with self.assertRaises(EmployeeNotFoundError):
            svc.submit_leave(
                employee_id=9999,
                leave_type="casual",
                start_date=future(10),
                end_date=future(12),
                reason="Test",
            )

    def test_submit_leave_overlap_detected(self):
        # First request
        svc.submit_leave(
            employee_id=3,
            leave_type="sick",
            start_date=future(15),
            end_date=future(17),
            reason="First request",
        )
        # Overlapping request
        with self.assertRaises(OverlappingLeaveError):
            svc.submit_leave(
                employee_id=3,
                leave_type="sick",
                start_date=future(16),
                end_date=future(18),
                reason="Overlapping",
            )

    def test_cancel_refunds_balance(self):
        # Submit
        result = svc.submit_leave(
            employee_id=2,
            leave_type="annual",
            start_date=future(20),
            end_date=future(22),
            reason="Cancel test",
        )
        req_id = result["request_id"]
        days   = result["days"]

        balance_before = svc.get_balance(2)
        annual_before  = balance_before["annual_total"] - balance_before["annual_used"]

        # Cancel
        svc.cancel_leave(employee_id=2, request_id=req_id)

        balance_after = svc.get_balance(2)
        annual_after  = balance_after["annual_total"] - balance_after["annual_used"]

        self.assertEqual(annual_after, annual_before + days)

    def test_non_manager_cannot_approve(self):
        result = svc.submit_leave(
            employee_id=2,
            leave_type="casual",
            start_date=future(25),
            end_date=future(26),
            reason="Approve test",
        )
        with self.assertRaises(UnauthorizedActionError):
            svc.approve_leave(manager_id=2, request_id=result["request_id"])

    def test_manager_can_approve(self):
        result = svc.submit_leave(
            employee_id=3,
            leave_type="casual",
            start_date=future(30),
            end_date=future(31),
            reason="Manager approve test",
        )
        approved = svc.approve_leave(manager_id=1, request_id=result["request_id"])
        self.assertEqual(approved["new_status"], "APPROVED")

    def test_cannot_cancel_approved_request(self):
        result = svc.submit_leave(
            employee_id=2,
            leave_type="sick",
            start_date=future(35),
            end_date=future(36),
            reason="Cancel approved test",
        )
        svc.approve_leave(manager_id=1, request_id=result["request_id"])
        with self.assertRaises(InvalidStatusTransitionError):
            svc.cancel_leave(employee_id=2, request_id=result["request_id"])

    def test_reject_refunds_balance(self):
        balance_before = svc.get_balance(2)
        sick_before = balance_before["sick_total"] - balance_before["sick_used"]

        # Ensure we land on a Monday by finding next Monday from future(45)
        base = date.today() + timedelta(days=45)
        days_to_monday = (7 - base.weekday()) % 7
        monday = base + timedelta(days=days_to_monday if days_to_monday else 7)
        tuesday = monday + timedelta(days=1)

        result = svc.submit_leave(
            employee_id=2,
            leave_type="sick",
            start_date=str(monday),
            end_date=str(tuesday),
            reason="Reject refund test",
        )
        days = result["days"]

        svc.reject_leave(manager_id=1, request_id=result["request_id"])

        balance_after = svc.get_balance(2)
        sick_after = balance_after["sick_total"] - balance_after["sick_used"]

        self.assertEqual(sick_after, sick_before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
