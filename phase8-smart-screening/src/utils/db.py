#!/usr/bin/env python3
"""
SQLite connection helper

Provides a centralized way to open SQLite connections with sane defaults
for stability under concurrent reads/writes.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Optional


def connect_db(db_path: str, row_factory: Optional[type] = None) -> sqlite3.Connection:
    """Create a SQLite connection with recommended PRAGMAs.

    - WAL journal for better concurrent read/write
    - Busy timeout to reduce lock errors
    - NORMAL synchronous for performance while keeping safety
    """
    conn = sqlite3.connect(db_path)
    try:
        # Apply recommended PRAGMAs per connection
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA busy_timeout=3000;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        if row_factory is not None:
            conn.row_factory = row_factory
    except Exception:
        # Do not fail if PRAGMA not applied; continue with defaults
        pass
    return conn


@contextmanager
def db_connection(db_path: str, row_factory: Optional[type] = None):
    """Context manager wrapper around connect_db."""
    conn = connect_db(db_path, row_factory=row_factory)
    try:
        yield conn
    finally:
        try:
            conn.close()
        except Exception:
            pass

