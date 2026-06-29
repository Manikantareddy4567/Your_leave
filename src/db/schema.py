"""
db/schema.py
Creates all tables and seeds default data.
Idempotent — safe to run multiple times.
"""

import sqlite3
from .connection import get_connection


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS employees (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL,
    email         TEXT    NOT NULL UNIQUE,
    department    TEXT    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'employee'
                          CHECK(role IN ('employee', 'manager')),
    password_hash TEXT    NOT NULL DEFAULT 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f',
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS leave_requests (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id  INTEGER NOT NULL REFERENCES employees(id),
    leave_type   TEXT    NOT NULL
                         CHECK(leave_type IN ('casual', 'sick', 'annual')),
    start_date   TEXT    NOT NULL,
    end_date     TEXT    NOT NULL,
    days         INTEGER NOT NULL,
    reason       TEXT    NOT NULL,
    status       TEXT    NOT NULL DEFAULT 'PENDING'
                         CHECK(status IN ('PENDING','APPROVED','REJECTED','CANCELLED')),
    approved_by  INTEGER REFERENCES employees(id),
    created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at   TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS leave_balances (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_id   INTEGER NOT NULL REFERENCES employees(id),
    year          INTEGER NOT NULL,
    casual_total  INTEGER NOT NULL DEFAULT 12,
    casual_used   INTEGER NOT NULL DEFAULT 0,
    sick_total    INTEGER NOT NULL DEFAULT 15,
    sick_used     INTEGER NOT NULL DEFAULT 0,
    annual_total  INTEGER NOT NULL DEFAULT 21,
    annual_used   INTEGER NOT NULL DEFAULT 0,
    UNIQUE(employee_id, year)
);

CREATE INDEX IF NOT EXISTS idx_requests_employee
    ON leave_requests(employee_id);
CREATE INDEX IF NOT EXISTS idx_requests_status
    ON leave_requests(status);
CREATE INDEX IF NOT EXISTS idx_balances_employee_year
    ON leave_balances(employee_id, year);
"""

SEED_SQL = """
INSERT OR IGNORE INTO employees (id, name, email, department, role, password_hash) VALUES
    (1, 'Alice Manager',  'alice@company.com',  'Engineering', 'manager',  'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f'),
    (2, 'Bob Developer',  'bob@company.com',    'Engineering', 'employee', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f'),
    (3, 'Carol Analyst',  'carol@company.com',  'Data',        'employee', 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f');
"""


def init_db() -> None:
    """Create schema and seed demo data."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        # Check if password_hash column exists, if not, add it
        cursor = conn.execute("PRAGMA table_info(employees)")
        columns = [row["name"] for row in cursor.fetchall()]
        if "password_hash" not in columns:
            conn.execute(
                "ALTER TABLE employees ADD COLUMN password_hash TEXT NOT NULL DEFAULT 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f'"
            )
        else:
            # Migrate any old 'password' hashes to the new 'password123' hash
            conn.execute(
                "UPDATE employees SET password_hash = 'ef92b778bafe771e89245b89ecbc08a44a4e166c06659911881f383d4473e94f' WHERE password_hash = '5e8837a0f70191585b4112630321a5414901178d41e75e40700567b4e1d5e90a'"
            )
        conn.executescript(SEED_SQL)
        conn.commit()
    finally:
        conn.close()
