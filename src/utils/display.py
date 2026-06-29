"""
utils/display.py
All terminal output formatting lives here.
Uses colorama for cross-platform color support.
CLI layer calls these — never prints directly.
"""

from colorama import Fore, Style, init as colorama_init
from tabulate import tabulate

colorama_init(autoreset=True)

# ── Status color map ─────────────────────────────────────────────
STATUS_COLOR = {
    "PENDING":   Fore.YELLOW,
    "APPROVED":  Fore.GREEN,
    "REJECTED":  Fore.RED,
    "CANCELLED": Fore.WHITE + Style.DIM,
}

LEAVE_TYPE_COLOR = {
    "casual": Fore.CYAN,
    "sick":   Fore.MAGENTA,
    "annual": Fore.BLUE,
}


def colored_status(status: str) -> str:
    color = STATUS_COLOR.get(status, "")
    return f"{color}{status}{Style.RESET_ALL}"


def colored_type(leave_type: str) -> str:
    color = LEAVE_TYPE_COLOR.get(leave_type, "")
    return f"{color}{leave_type.upper()}{Style.RESET_ALL}"


def success(msg: str) -> None:
    print(f"\n{Fore.GREEN}✔  {msg}{Style.RESET_ALL}\n")


def error(msg: str) -> None:
    print(f"\n{Fore.RED}✖  {msg}{Style.RESET_ALL}\n")


def info(msg: str) -> None:
    print(f"\n{Fore.CYAN}ℹ  {msg}{Style.RESET_ALL}\n")


def header(msg: str) -> None:
    bar = "─" * (len(msg) + 4)
    print(f"\n{Fore.BLUE}{Style.BRIGHT}{bar}")
    print(f"  {msg}")
    print(f"{bar}{Style.RESET_ALL}\n")


def print_requests_table(requests: list[dict], show_employee: bool = False) -> None:
    if not requests:
        info("No leave requests found.")
        return

    rows = []
    for r in requests:
        row = [
            r["id"],
            colored_type(r["leave_type"]),
            r["start_date"],
            r["end_date"],
            r["days"],
            colored_status(r["status"]),
            r["reason"][:40] + ("…" if len(r["reason"]) > 40 else ""),
        ]
        if show_employee:
            row.insert(1, r.get("employee_name", "—"))
        rows.append(row)

    cols = ["ID", "Type", "From", "To", "Days", "Status", "Reason"]
    if show_employee:
        cols.insert(1, "Employee")

    print(tabulate(rows, headers=cols, tablefmt="rounded_outline"))
    print()


def print_balance_table(balance: dict, employee_name: str) -> None:
    header(f"Leave Balance — {employee_name} ({balance['year']})")

    rows = [
        [colored_type("casual"),
         balance["casual_total"],
         balance["casual_used"],
         balance["casual_total"] - balance["casual_used"]],
        [colored_type("sick"),
         balance["sick_total"],
         balance["sick_used"],
         balance["sick_total"] - balance["sick_used"]],
        [colored_type("annual"),
         balance["annual_total"],
         balance["annual_used"],
         balance["annual_total"] - balance["annual_used"]],
    ]

    print(tabulate(
        rows,
        headers=["Type", "Total", "Used", "Available"],
        tablefmt="rounded_outline"
    ))
    print()


def print_employees_table(employees: list[dict]) -> None:
    rows = [[e["id"], e["name"], e["email"], e["department"], e["role"]]
            for e in employees]
    print(tabulate(
        rows,
        headers=["ID", "Name", "Email", "Department", "Role"],
        tablefmt="rounded_outline"
    ))
    print()
