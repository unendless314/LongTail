#!/usr/bin/env python3
"""
Disable consistently failing RSS sources based on recent health logs.

Default policy:
- Look back 14 days (configurable via --days)
- Consider sources with at least 5 attempts (configurable via --min)
- If all attempts are 'error' (no 'success'/'no_new'/'not_modified'), set sources.disabled = 1

This is reversible by manually setting disabled = 0 in the DB.
"""

import argparse
import sqlite3
from typing import Tuple

import sys
import os


def disable_consistently_failing_sources(db_path: str, days: int, minimum: int) -> Tuple[int, int]:
    conn = sqlite3.connect(db_path)
    conn.execute('PRAGMA foreign_keys = ON')
    cur = conn.cursor()

    # Ensure schema exists
    cur.execute(
        "CREATE TABLE IF NOT EXISTS run_history (id INTEGER PRIMARY KEY AUTOINCREMENT, started_at TEXT NOT NULL)"
    )
    cur.execute(
        "CREATE TABLE IF NOT EXISTS fetch_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, run_id INT, source_id INT, outcome TEXT NOT NULL)"
    )
    try:
        cur.execute("PRAGMA table_info(sources)")
        cols = {row[1] for row in cur.fetchall()}
        if 'disabled' not in cols:
            cur.execute("ALTER TABLE sources ADD COLUMN disabled INTEGER DEFAULT 0")
    except sqlite3.Error:
        pass

    # Windowed run_ids
    cur.execute(
        "SELECT id FROM run_history WHERE started_at >= datetime('now', ?) ORDER BY id DESC",
        (f"-{int(days)} days",),
    )
    run_ids = [r[0] for r in cur.fetchall()]
    if not run_ids:
        conn.close()
        return (0, 0)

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
        [*run_ids, int(minimum)],
    )
    rows = cur.fetchall()
    considered = len(rows)
    disabled = 0
    for source_id, err_cnt, ok_cnt, total in rows:
        cur.execute("UPDATE sources SET disabled = 1 WHERE id = ?", (int(source_id),))
        disabled += 1

    conn.commit()
    conn.close()
    return (considered, disabled)


def main():
    parser = argparse.ArgumentParser(description="Disable failing RSS sources based on health logs")
    parser.add_argument("--db", default=os.environ.get("DB_PATH", "data/rss.db"), help="Path to SQLite DB")
    parser.add_argument("--days", type=int, default=14, help="Lookback window in days")
    parser.add_argument("--min", dest="minimum", type=int, default=5, help="Minimum attempts in window")
    args = parser.parse_args()

    considered, disabled = disable_consistently_failing_sources(args.db, args.days, args.minimum)
    print(f"Considered: {considered} sources; Disabled: {disabled}")


if __name__ == "__main__":
    main()

