#!/usr/bin/env python3
"""
Cleanup script for old messages
Removes messages older than specified days (default: 90)
"""

import sqlite3
import sys
from pathlib import Path


def cleanup_old_messages(db_path: str = 'data/telegram.db', days: int = 90):
    """Delete messages older than specified days

    Args:
        db_path: Path to SQLite database file
        days: Delete messages older than this many days (default: 90)
    """
    db_file = Path(db_path)
    if not db_file.exists():
        print(f"❌ Database not found: {db_path}")
        sys.exit(1)

    try:
        conn = sqlite3.connect(db_path)

        # Count messages to be deleted
        cursor = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE date < datetime('now', ? || ' days')",
            (f'-{days}',)
        )
        count_before = cursor.fetchone()[0]

        if count_before == 0:
            print(f"✅ No messages older than {days} days found")
            conn.close()
            return

        # Delete old messages
        cursor = conn.execute(
            "DELETE FROM messages WHERE date < datetime('now', ? || ' days')",
            (f'-{days}',)
        )
        deleted = cursor.rowcount
        conn.commit()

        # Vacuum to reclaim disk space
        print(f"🗑️  Deleted {deleted} messages older than {days} days")
        print("🔄 Vacuuming database to reclaim space...")
        conn.execute("VACUUM")
        conn.commit()

        # Get database size
        db_size_mb = db_file.stat().st_size / (1024 * 1024)
        print(f"✅ Cleanup complete. Database size: {db_size_mb:.2f} MB")

        conn.close()

    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    # Parse command line arguments
    db_path = sys.argv[1] if len(sys.argv) > 1 else 'data/telegram.db'
    days = int(sys.argv[2]) if len(sys.argv) > 2 else 90

    print(f"🧹 Cleaning up messages older than {days} days from {db_path}")
    cleanup_old_messages(db_path, days)
