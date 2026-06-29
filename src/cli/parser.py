"""
cli/parser.py
Builds the full argparse command tree.
Separated from main.py so it can be imported in tests.
"""

import argparse
from .commands import (
    cmd_employees, cmd_submit, cmd_view,
    cmd_balance, cmd_cancel, cmd_approve,
    cmd_reject, cmd_pending,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="leave",
        description="Employee Leave Request Management System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  leave employees
  leave submit --emp 2 --type casual --start 2025-08-01 --end 2025-08-03 --reason "Family trip"
  leave view   --emp 2
  leave balance --emp 2
  leave cancel  --emp 2 --req 1
  leave pending --manager 1
  leave approve --manager 1 --req 1
  leave reject  --manager 1 --req 1
        """
    )

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    sub.required = True

    # ── employees ───────────────────────────────────────────────
    sub.add_parser("employees", help="List all employees and their IDs")\
       .set_defaults(func=cmd_employees)

    # ── submit ──────────────────────────────────────────────────
    p_submit = sub.add_parser("submit", help="Submit a new leave request")
    p_submit.add_argument("--emp",    dest="employee_id", type=int, required=True,
                          metavar="ID", help="Your employee ID")
    p_submit.add_argument("--type",   dest="leave_type",  required=True,
                          choices=["casual", "sick", "annual"],
                          help="Leave type")
    p_submit.add_argument("--start",  required=True, metavar="YYYY-MM-DD",
                          help="Start date")
    p_submit.add_argument("--end",    required=True, metavar="YYYY-MM-DD",
                          help="End date")
    p_submit.add_argument("--reason", required=True, help="Reason for leave")
    p_submit.set_defaults(func=cmd_submit)

    # ── view ─────────────────────────────────────────────────────
    p_view = sub.add_parser("view", help="View your leave requests")
    p_view.add_argument("--emp", dest="employee_id", type=int, required=True,
                        metavar="ID", help="Employee ID")
    p_view.set_defaults(func=cmd_view)

    # ── balance ──────────────────────────────────────────────────
    p_bal = sub.add_parser("balance", help="Check leave balance")
    p_bal.add_argument("--emp", dest="employee_id", type=int, required=True,
                       metavar="ID", help="Employee ID")
    p_bal.set_defaults(func=cmd_balance)

    # ── cancel ───────────────────────────────────────────────────
    p_cancel = sub.add_parser("cancel", help="Cancel a pending leave request")
    p_cancel.add_argument("--emp", dest="employee_id", type=int, required=True,
                          metavar="ID", help="Your employee ID")
    p_cancel.add_argument("--req", dest="request_id", type=int, required=True,
                          metavar="ID", help="Request ID to cancel")
    p_cancel.set_defaults(func=cmd_cancel)

    # ── pending ──────────────────────────────────────────────────
    p_pending = sub.add_parser("pending", help="List all pending requests (manager)")
    p_pending.add_argument("--manager", dest="manager_id", type=int, required=True,
                           metavar="ID", help="Manager employee ID")
    p_pending.set_defaults(func=cmd_pending)

    # ── approve ──────────────────────────────────────────────────
    p_approve = sub.add_parser("approve", help="Approve a leave request (manager)")
    p_approve.add_argument("--manager", dest="manager_id", type=int, required=True,
                           metavar="ID", help="Manager employee ID")
    p_approve.add_argument("--req", dest="request_id", type=int, required=True,
                           metavar="ID", help="Request ID to approve")
    p_approve.set_defaults(func=cmd_approve)

    # ── reject ───────────────────────────────────────────────────
    p_reject = sub.add_parser("reject", help="Reject a leave request (manager)")
    p_reject.add_argument("--manager", dest="manager_id", type=int, required=True,
                          metavar="ID", help="Manager employee ID")
    p_reject.add_argument("--req", dest="request_id", type=int, required=True,
                          metavar="ID", help="Request ID to reject")
    p_reject.set_defaults(func=cmd_reject)

    return parser
