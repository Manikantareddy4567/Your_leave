"""
db/connection.py
Manages SQLite connection lifecycle.
Single connection per process, WAL mode for better concurrency.
"""

import sqlite3
import os
from pathlib import Path

DB_PATH = Path(os.environ.get("LEAVE_DB_PATH", "leave_system.db"))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row          # dict-like row access
    conn.execute("PRAGMA journal_mode=WAL") # better write performance
    conn.execute("PRAGMA foreign_keys=ON")  # enforce FK constraints
    return conn


def close(conn: sqlite3.Connection) -> None:
    if conn:
        conn.close()
