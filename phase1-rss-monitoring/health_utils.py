#!/usr/bin/env python3
"""
Health logging utilities for RSS runs and per-source outcomes.

Goals:
- Persist each run's summary (start/end, counts) in SQLite (`run_history`).
- Persist per-source outcome for each run (`fetch_logs`).
- Provide schema bootstrap helpers that are safe to call multiple times.
- Provide helpers to begin/finish a run and record each source result.
- Implement intelligent error classification for optimal source management.

Outcomes tracked are intentionally simple and robust:
- 'success'     : fetched and saved at least 1 new article
- 'no_new'      : fetched but no new article saved (reachable/OK)
- 'not_modified': HTTP 304 via ETag (reachable/OK, skipped)
- 'error_temp'  : temporary error (timeout, DNS, 5xx) - longer observation
- 'error_perm'  : permanent error (404, 410, NXDOMAIN) - shorter observation  
- 'error_auth'  : authentication error (401, 403) - needs manual review
- 'error'       : generic error (backward compatibility)

We prefer a separate log table over mutating the `sources` table to
avoid coupling and allow retrospective analysis (e.g., last 14 days).
"""

from __future__ import annotations

import sqlite3
import re
from datetime import datetime, timezone
from typing import Optional, Dict, Union, Any, List, Tuple
import urllib.error

import config
from db import get_direct_connection


# Error classification system
ERROR_CLASSIFICATION = {
    'permanent': {
        # HTTP permanent client errors
        'http_codes': [400, 404, 410, 451],  # Bad Request, Not Found, Gone, Unavailable For Legal Reasons
        # DNS permanent failures
        'dns_errors': ['NXDOMAIN', 'domain not found', 'name not found', 'domain does not exist'],
        # SSL permanent failures
        'ssl_errors': ['certificate verify failed', 'certificate has expired', 'ssl certificate problem'],
        # Network permanent failures
        'network_errors': ['connection refused permanently']
    },
    'temporary': {
        # HTTP temporary server errors and rate limiting
        'http_codes': [429, 500, 502, 503, 504, 520, 521, 522, 523, 524],
        # Timeout related errors
        'timeout_errors': ['timeout', 'timed out', 'read timeout', 'connection timeout'],
        # DNS temporary failures
        'dns_errors': ['temporary failure in name resolution', 'dns lookup failed', 'resolution temporarily failed'],
        # Network temporary failures
        'network_errors': ['connection reset', 'connection aborted', 'network unreachable'],
        # Server temporary unavailability
        'server_errors': ['service unavailable', 'temporarily unavailable']
    },
    'auth': {
        # Authentication and authorization issues
        'http_codes': [401, 403, 407],  # Unauthorized, Forbidden, Proxy Authentication Required
        'auth_errors': ['authentication required', 'access denied', 'unauthorized', 'authorization failed']
    }
}


def classify_error(error: Union[Exception, str, int]) -> str:
    """
    Classify error into appropriate category for intelligent source management.
    
    Args:
        error: Exception object, error message string, or HTTP status code
        
    Returns:
        One of: 'error_temp', 'error_perm', 'error_auth', 'error'
    """
    # Handle HTTP status codes
    if isinstance(error, int):
        http_code = error
        for category, patterns in ERROR_CLASSIFICATION.items():
            if http_code in patterns.get('http_codes', []):
                if category == 'permanent':
                    return 'error_perm'
                elif category == 'temporary':
                    return 'error_temp'
                elif category == 'auth':
                    return 'error_auth'
        return 'error'  # Unknown HTTP code
    
    # Handle HTTP errors from urllib
    if isinstance(error, urllib.error.HTTPError):
        return classify_error(error.code)
    
    # Convert to string for text analysis
    error_text = str(error).lower()
    
    # Check each category's patterns
    for category, patterns in ERROR_CLASSIFICATION.items():
        # Check specific error patterns
        for pattern_type, pattern_list in patterns.items():
            if pattern_type == 'http_codes':
                continue  # Already handled above
            
            for pattern in pattern_list:
                if pattern.lower() in error_text:
                    if category == 'permanent':
                        return 'error_perm'
                    elif category == 'temporary':
                        return 'error_temp'
                    elif category == 'auth':
                        return 'error_auth'
    
    # Check for specific timeout patterns (common case)
    if any(timeout_word in error_text for timeout_word in ['timeout', 'timed out']):
        return 'error_temp'
    
    # Default to generic error
    return 'error'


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
    error_details TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (run_id) REFERENCES run_history(id),
    FOREIGN KEY (source_id) REFERENCES sources(id)
)
"""


def _conn(db_path: Optional[str] = None) -> sqlite3.Connection:
    return get_direct_connection(db_path)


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
    
    # Add error_details column to fetch_logs if it doesn't exist
    try:
        cur.execute("PRAGMA table_info(fetch_logs)")
        fetch_logs_columns = {row[1] for row in cur.fetchall()}
        if "error_details" not in fetch_logs_columns:
            cur.execute("ALTER TABLE fetch_logs ADD COLUMN error_details TEXT")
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
    error_details: Optional[Union[Exception, str, int]] = None,
) -> None:
    """Insert one per-source outcome row for this run and update run counters."""
    valid_outcomes = {"success", "no_new", "not_modified", "error", "error_temp", "error_perm", "error_auth"}
    
    # If error_details provided and outcome is generic 'error', classify it
    if outcome == "error" and error_details is not None:
        outcome = classify_error(error_details)
    elif outcome not in valid_outcomes:
        outcome = "error"

    # Convert error_details to string for storage
    error_details_str = None
    if error_details is not None:
        if isinstance(error_details, Exception):
            # Store exception type and message
            error_details_str = f"{type(error_details).__name__}: {str(error_details)}"
        else:
            error_details_str = str(error_details)

    conn = _conn(db_path)
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO fetch_logs (run_id, source_id, outcome, new_articles, error_details) VALUES (?, ?, ?, ?, ?)",
        (int(run_id), int(source_id), outcome, int(new_articles), error_details_str),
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
        # All error types count as errors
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
    perm_error_days: int = 3,  # Shorter observation for permanent errors
    perm_error_attempts: int = 2,  # Fewer attempts needed for permanent errors
) -> Dict[str, int]:
    """
    Intelligently disable sources based on error classification:
    - Permanent errors (404, 410, NXDOMAIN): faster disabling
    - Temporary errors (timeout, 5xx): longer observation period
    - Auth errors: separate handling (manual review recommended)

    Args:
        days: Observation window for temporary errors
        min_attempts: Minimum attempts for temporary errors
        perm_error_days: Shorter window for permanent errors
        perm_error_attempts: Fewer attempts needed for permanent errors

    Returns a summary dict with counts by error type.
    """
    conn = _conn(db_path)
    cur = conn.cursor()
    
    results = {
        "permanent_disabled": 0,
        "temporary_disabled": 0, 
        "auth_flagged": 0,
        "total_considered": 0
    }

    # Handle permanent errors with shorter observation period
    cur.execute(
        """
        SELECT id FROM run_history
        WHERE started_at >= datetime('now', ?)
        ORDER BY id DESC
        """,
        (f"-{int(perm_error_days)} days",),
    )
    perm_run_ids = [row[0] for row in cur.fetchall()]
    
    if perm_run_ids:
        placeholders = ",".join(["?"] * len(perm_run_ids))
        cur.execute(
            f"""
            SELECT source_id,
                   SUM(CASE WHEN outcome = 'error_perm' THEN 1 ELSE 0 END) AS perm_err_cnt,
                   SUM(CASE WHEN outcome IN ('success','no_new','not_modified') THEN 1 ELSE 0 END) AS ok_cnt,
                   COUNT(*) AS total
            FROM fetch_logs
            WHERE run_id IN ({placeholders})
            GROUP BY source_id
            HAVING total >= ? AND perm_err_cnt >= ? AND ok_cnt = 0
            """,
            [*perm_run_ids, int(perm_error_attempts), int(perm_error_attempts)],
        )
        
        for source_id, perm_err_cnt, ok_cnt, total in cur.fetchall():
            try:
                cur.execute(
                    "UPDATE sources SET disabled = 1 WHERE id = ?",
                    (int(source_id),),
                )
                results["permanent_disabled"] += 1
                results["total_considered"] += 1
            except sqlite3.Error:
                continue

    # Handle temporary errors with longer observation period
    cur.execute(
        """
        SELECT id FROM run_history
        WHERE started_at >= datetime('now', ?)
        ORDER BY id DESC
        """,
        (f"-{int(days)} days",),
    )
    temp_run_ids = [row[0] for row in cur.fetchall()]
    
    if temp_run_ids:
        placeholders = ",".join(["?"] * len(temp_run_ids))
        cur.execute(
            f"""
            SELECT source_id,
                   SUM(CASE WHEN outcome IN ('error_temp', 'error') THEN 1 ELSE 0 END) AS temp_err_cnt,
                   SUM(CASE WHEN outcome IN ('success','no_new','not_modified') THEN 1 ELSE 0 END) AS ok_cnt,
                   COUNT(*) AS total
            FROM fetch_logs
            WHERE run_id IN ({placeholders})
              AND source_id NOT IN (
                  SELECT id FROM sources WHERE disabled = 1  -- Skip already disabled
              )
            GROUP BY source_id
            HAVING total >= ? AND temp_err_cnt = total AND ok_cnt = 0
            """,
            [*temp_run_ids, int(min_attempts)],
        )
        
        for source_id, temp_err_cnt, ok_cnt, total in cur.fetchall():
            try:
                cur.execute(
                    "UPDATE sources SET disabled = 1 WHERE id = ?",
                    (int(source_id),),
                )
                results["temporary_disabled"] += 1
                results["total_considered"] += 1
            except sqlite3.Error:
                continue

    # Flag auth errors for manual review (don't auto-disable)
    if temp_run_ids:
        placeholders = ",".join(["?"] * len(temp_run_ids))
        cur.execute(
            f"""
            SELECT source_id, COUNT(*) as auth_errors
            FROM fetch_logs
            WHERE run_id IN ({placeholders}) AND outcome = 'error_auth'
            GROUP BY source_id
            HAVING auth_errors >= ?
            """,
            [*temp_run_ids, 2],  # Flag after 2 auth errors
        )
        results["auth_flagged"] = len(cur.fetchall())

    conn.commit()
    conn.close()
    return results

