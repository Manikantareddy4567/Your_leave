"""
db/repository.py
Repository pattern — all raw SQL lives here.
Services call these methods; they never touch SQL directly.
Returns plain dicts or None. No business logic here.
"""

import sqlite3
from typing import Optional
from .connection import get_connection


# ── Employee ─────────────────────────────────────────────────────

def get_employee(employee_id: int) -> Optional[dict]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM employees WHERE id = ?", (employee_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_all_employees() -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute("SELECT * FROM employees ORDER BY name").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


# ── Leave Balance ────────────────────────────────────────────────

def get_balance(employee_id: int, year: int) -> Optional[dict]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM leave_balances WHERE employee_id=? AND year=?",
            (employee_id, year)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def ensure_balance(employee_id: int, year: int) -> dict:
    """Create balance row for year if it doesn't exist, then return it."""
    conn = get_connection()
    try:
        conn.execute(
            """INSERT OR IGNORE INTO leave_balances (employee_id, year)
               VALUES (?, ?)""",
            (employee_id, year)
        )
        conn.commit()
        row = conn.execute(
            "SELECT * FROM leave_balances WHERE employee_id=? AND year=?",
            (employee_id, year)
        ).fetchone()
        return dict(row)
    finally:
        conn.close()


def deduct_balance(employee_id: int, year: int, leave_type: str, days: int) -> None:
    col = f"{leave_type}_used"
    conn = get_connection()
    try:
        conn.execute(
            f"UPDATE leave_balances SET {col} = {col} + ? WHERE employee_id=? AND year=?",
            (days, employee_id, year)
        )
        conn.commit()
    finally:
        conn.close()


def restore_balance(employee_id: int, year: int, leave_type: str, days: int) -> None:
    col = f"{leave_type}_used"
    conn = get_connection()
    try:
        conn.execute(
            f"UPDATE leave_balances SET {col} = MAX(0, {col} - ?) WHERE employee_id=? AND year=?",
            (days, employee_id, year)
        )
        conn.commit()
    finally:
        conn.close()


# ── Leave Request ────────────────────────────────────────────────

def create_request(
    employee_id: int, leave_type: str,
    start_date: str, end_date: str,
    days: int, reason: str
) -> int:
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO leave_requests
               (employee_id, leave_type, start_date, end_date, days, reason)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (employee_id, leave_type, start_date, end_date, days, reason)
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_request(request_id: int) -> Optional[dict]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM leave_requests WHERE id = ?", (request_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_requests_by_employee(employee_id: int) -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT * FROM leave_requests
               WHERE employee_id = ?
               ORDER BY created_at DESC""",
            (employee_id,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_pending_requests() -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            """SELECT lr.*, e.name as employee_name, e.department
               FROM leave_requests lr
               JOIN employees e ON lr.employee_id = e.id
               WHERE lr.status = 'PENDING'
               ORDER BY lr.created_at ASC"""
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_overlapping_requests(
    employee_id: int, start_date: str, end_date: str,
    exclude_id: Optional[int] = None
) -> list[dict]:
    conn = get_connection()
    try:
        query = """
            SELECT * FROM leave_requests
            WHERE employee_id = ?
              AND status NOT IN ('CANCELLED', 'REJECTED')
              AND start_date <= ?
              AND end_date   >= ?
        """
        params = [employee_id, end_date, start_date]
        if exclude_id:
            query += " AND id != ?"
            params.append(exclude_id)
        rows = conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def update_request_status(
    request_id: int, status: str,
    approved_by: Optional[int] = None
) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """UPDATE leave_requests
               SET status = ?, approved_by = ?,
                   updated_at = datetime('now')
               WHERE id = ?""",
            (status, approved_by, request_id)
        )
        conn.commit()
    finally:
        conn.close()


# ── Employee Management (CRUD) ───────────────────────────────────

def get_employee_by_email(email: str) -> Optional[dict]:
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM employees WHERE email = ?", (email,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def create_employee(name: str, email: str, department: str, role: str, password_hash: str) -> int:
    conn = get_connection()
    try:
        cursor = conn.execute(
            """INSERT INTO employees (name, email, department, role, password_hash)
               VALUES (?, ?, ?, ?, ?)""",
            (name, email, department, role, password_hash)
        )
        employee_id = cursor.lastrowid
        
        # Seed leave balance automatically for current year
        from datetime import date
        year = date.today().year
        conn.execute(
            """INSERT OR IGNORE INTO leave_balances (employee_id, year)
               VALUES (?, ?)""",
            (employee_id, year)
        )
        
        conn.commit()
        return employee_id
    finally:
        conn.close()


def update_employee(employee_id: int, name: str, email: str, department: str, role: str, password_hash: Optional[str] = None) -> None:
    conn = get_connection()
    try:
        if password_hash:
            conn.execute(
                """UPDATE employees
                   SET name = ?, email = ?, department = ?, role = ?, password_hash = ?
                   WHERE id = ?""",
                (name, email, department, role, password_hash, employee_id)
            )
        else:
            conn.execute(
                """UPDATE employees
                   SET name = ?, email = ?, department = ?, role = ?
                   WHERE id = ?""",
                (name, email, department, role, employee_id)
            )
        conn.commit()
    finally:
        conn.close()


def delete_employee(employee_id: int) -> None:
    conn = get_connection()
    try:
        # Delete related requests and balances manually to satisfy FK integrity constraints
        conn.execute("DELETE FROM leave_requests WHERE employee_id = ?", (employee_id,))
        conn.execute("UPDATE leave_requests SET approved_by = NULL WHERE approved_by = ?", (employee_id,))
        conn.execute("DELETE FROM leave_balances WHERE employee_id = ?", (employee_id,))
        conn.execute("DELETE FROM employees WHERE id = ?", (employee_id,))
        conn.commit()
    finally:
        conn.close()


def update_password(employee_id: int, password_hash: str) -> None:
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE employees SET password_hash = ? WHERE id = ?",
            (password_hash, employee_id)
        )
        conn.commit()
    finally:
        conn.close()

