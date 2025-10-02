#!/usr/bin/env python3
"""
Database initialization script for Phase 2 - Telegram Channel Monitoring
Executes schema.sql to create tables and indexes
"""

import sqlite3
import sys
from pathlib import Path

def init_database(db_path: str = 'data/telegram.db', schema_path: str = 'scripts/schema.sql'):
    """Initialize database with schema from schema.sql

    Args:
        db_path: Path to SQLite database file
        schema_path: Path to schema.sql file
    """
    # Create data directory if not exists
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    # Read schema file
    schema_file = Path(schema_path)
    if not schema_file.exists():
        print(f"❌ Schema file not found: {schema_path}")
        sys.exit(1)

    schema_sql = schema_file.read_text()

    # Connect and execute schema
    try:
        conn = sqlite3.connect(db_path)
        conn.executescript(schema_sql)
        conn.commit()

        # Verify table creation
        cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='messages'")
        if cursor.fetchone():
            print(f"✅ Database initialized successfully: {db_path}")

            # Show table info
            cursor = conn.execute("PRAGMA table_info(messages)")
            columns = cursor.fetchall()
            print(f"\n📋 Table 'messages' has {len(columns)} columns:")
            for col in columns:
                print(f"   - {col[1]} ({col[2]})")

            # Show indexes
            cursor = conn.execute("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name='messages'")
            indexes = cursor.fetchall()
            print(f"\n🔍 Created {len(indexes)} indexes:")
            for idx in indexes:
                print(f"   - {idx[0]}")
        else:
            print("❌ Table creation failed")
            sys.exit(1)

        conn.close()

    except sqlite3.Error as e:
        print(f"❌ Database error: {e}")
        sys.exit(1)

if __name__ == '__main__':
    # Allow custom paths from command line
    db_path = sys.argv[1] if len(sys.argv) > 1 else 'data/telegram.db'
    schema_path = sys.argv[2] if len(sys.argv) > 2 else 'scripts/schema.sql'

    init_database(db_path, schema_path)
