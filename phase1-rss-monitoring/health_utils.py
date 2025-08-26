#!/usr/bin/env python3
"""
Health logging utilities for RSS runs and per-source outcomes.

Goals:
- Persist each run's summary (start/end, counts) in SQLite (`run_history`).
- Persist per-source outcome for each run (`fetch_logs`).
- Provide schema bootstrap helpers that are safe to call multiple times.
- Provide helpers to begin/finish a run and record each source result.

Outcomes tracked are intentionally simple and robust:
- 'success'     : fetched and saved at least 1 new article
- 'no_new'      : fetched but no new article saved (reachable/OK)
- 'not_modified': HTTP 304 via ETag (reachable/OK, skipped)
- 'error'       : unreachable or failed after retries

We prefer a separate log table over mutating the `sources` table to
avoid coupling and allow retrospective analysis (e.g., last 14 days).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Optional, Dict

import config


RUN_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS run_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    total_sources INTEGER NOT NULL,
    processed_sources INTEGER DEFAULT 0,
    new_articles INTEGER DEFAULT 0,
    ok INTEGER DEFAULT 0,
    not_modified INTEGER DEFAULT 0,
    no_new INTEGER DEFAULT 0,
    errors INTEGER DEFAULT 0
)
"""

FETCH_LOGS_SQL = """
CREATE TABLE IF NOT EXISTS fetch_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id INTEGER NOT NULL,
    source_id INTEGER NOT NULL,
    outcome TEXT NOT NULL,
    new_articles INTEGER DEFAULT 0,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (run_id) REFERENCES run_history(id),
    FOREIGN KEY (source_id) REFERENCES sources(id)
)
"""


def _conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path or config.DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_health_schema(db_path: Optional[str] = None) -> None:
    """Create logging tables if missing. Safe to call repeatedly."""
    conn = _conn(db_path)
    cur = conn.cursor()
    cur.execute(RUN_TABLE_SQL)
    cur.execute(FETCH_LOGS_SQL)
    # Optional: add a soft-disable flag to sources for pruning workflows
    try:
        cur.execute("PRAGMA table_info(sources)")
        columns = {row[1] for row in cur.fetchall()}
        if "disabled" not in columns:
            cur.execute("ALTER TABLE sources ADD COLUMN disabled INTEGER DEFAULT 0")
    except sqlite3.Error:
        pass
    conn.commit()
    conn.close()


def begin_run(total_sources: int, db_path: Optional[str] = None) -> int:
    """Insert a run_history row and return the run_id."""
    conn = _conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO run_history (started_at, total_sources) VALUES (?, ?)",
        (datetime.now(timezone.utc).isoformat(), int(total_sources)),
    )
    run_id = cur.lastrowid
    conn.commit()
    conn.close()
    return run_id


def record_fetch_result(
    run_id: int,
    source_id: int,
    outcome: str,
    new_articles: int = 0,
    db_path: Optional[str] = None,
) -> None:
    """Insert one per-source outcome row for this run and update run counters."""
    if outcome not in {"success", "no_new", "not_modified", "error"}:
        outcome = "error"

    conn = _conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO fetch_logs (run_id, source_id, outcome, new_articles) VALUES (?, ?, ?, ?)",
        (int(run_id), int(source_id), outcome, int(new_articles)),
    )

    # Update aggregate counters in run_history
    fields = {"processed_sources": 1, "new_articles": max(0, int(new_articles))}
    if outcome == "success":
        fields["ok"] = 1
    elif outcome == "no_new":
        fields["no_new"] = 1
        fields["ok"] = 1  # count as reachable
    elif outcome == "not_modified":
        fields["not_modified"] = 1
        fields["ok"] = 1  # reachable via 304
    else:
        fields["errors"] = 1

    set_clause = ", ".join(f"{k} = {k} + ?" for k in fields.keys())
    cur.execute(
        f"UPDATE run_history SET {set_clause} WHERE id = ?",
        [*fields.values(), int(run_id)],
    )

    conn.commit()
    conn.close()


def finish_run(run_id: int, db_path: Optional[str] = None) -> None:
    """Mark run finished with finished_at timestamp."""
    conn = _conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "UPDATE run_history SET finished_at = ? WHERE id = ?",
        (datetime.now(timezone.utc).isoformat(), int(run_id)),
    )
    conn.commit()
    conn.close()


def disable_consistently_failing_sources(
    days: int = 14,
    min_attempts: int = 5,
    db_path: Optional[str] = None,
) -> Dict[str, int]:
    """
    Disable sources that had only 'error' outcomes within the last `days` and
    at least `min_attempts` attempts.

    Returns a small summary dict with counts.
    """
    conn = _conn(db_path)
    cur = conn.cursor()

    # Find run ids within window
    cur.execute(
        """
        SELECT id, started_at FROM run_history
        WHERE started_at >= datetime('now', ?)
        ORDER BY id DESC
        """,
        (f"-{int(days)} days",),
    )
    run_ids = [row[0] for row in cur.fetchall()]
    if not run_ids:
        conn.close()
        return {"considered": 0, "disabled": 0}

    placeholders = ",".join(["?"] * len(run_ids))
    cur.execute(
        f"""
        SELECT source_id,
               SUM(CASE WHEN outcome = 'error' THEN 1 ELSE 0 END) AS err_cnt,
               SUM(CASE WHEN outcome IN ('success','no_new','not_modified') THEN 1 ELSE 0 END) AS ok_cnt,
               COUNT(*) AS total
        FROM fetch_logs
        WHERE run_id IN ({placeholders})
        GROUP BY source_id
        HAVING total >= ? AND ok_cnt = 0
        """,
        [*run_ids, int(min_attempts)],
    )
    rows = cur.fetchall()
    considered = len(rows)
    disabled = 0
    for source_id, err_cnt, ok_cnt, total in rows:
        try:
            cur.execute(
                "UPDATE sources SET disabled = 1 WHERE id = ?",
                (int(source_id),),
            )
            disabled += 1
        except sqlite3.Error:
            continue

    conn.commit()
    conn.close()
    return {"considered": considered, "disabled": disabled}

