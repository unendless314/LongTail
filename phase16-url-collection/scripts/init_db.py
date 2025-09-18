#!/usr/bin/env python3
"""
Database initialization script for Phase 16 URL Collection Module

Reads scripts/schema.sql as the single source of truth for database schema,
then imports categories and sources from YAML configuration files.

Usage:
    python scripts/init_db.py --db db/rss.db --config-dir config
"""

import argparse
import sqlite3
import yaml
import sys
from pathlib import Path
from typing import Dict, List, Optional

# Import parse_boolean for strict boolean parsing
sys.path.append(str(Path(__file__).parent.parent))
from lib.config import parse_boolean


def execute_schema(db_path: str, schema_path: str) -> None:
    """
    Execute SQL schema file to create database structure.
    Uses scripts/schema.sql as the single source of truth.
    """
    schema_file = Path(schema_path)
    if not schema_file.exists():
        raise FileNotFoundError(f"Schema file not found: {schema_path}")

    print(f"Reading schema from: {schema_path}")
    try:
        with open(schema_file, 'r', encoding='utf-8') as f:
            schema_sql = f.read()
    except Exception as e:
        print(f"Error reading schema file: {e}", file=sys.stderr)
        sys.exit(1)

    # Ensure parent directory exists
    db_file = Path(db_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)

    print(f"Initializing database: {db_path}")
    try:
        with sqlite3.connect(db_path) as conn:
            # Execute the complete schema (includes PRAGMA settings)
            conn.executescript(schema_sql)
            print("✅ Database schema created successfully")
    except Exception as e:
        print(f"Error creating database schema: {e}", file=sys.stderr)
        sys.exit(1)


def load_yaml_config(config_dir: str) -> tuple[Dict, List[Dict]]:
    """
    Load categories and sources from YAML configuration files.

    Returns:
        tuple: (categories_dict, sources_list)
    """
    config_path = Path(config_dir)
    categories_file = config_path / "categories.yaml"
    sources_file = config_path / "rss-sources.yaml"

    # Load categories
    categories = {}
    if categories_file.exists():
        try:
            with open(categories_file, 'r', encoding='utf-8') as f:
                categories_data = yaml.safe_load(f)
                categories = categories_data.get('categories', {})
            print(f"✅ Loaded {len(categories)} categories from {categories_file}")
        except Exception as e:
            print(f"Error loading categories: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(f"Warning: Categories file not found: {categories_file}")

    # Load sources
    sources = []
    if sources_file.exists():
        try:
            with open(sources_file, 'r', encoding='utf-8') as f:
                sources_data = yaml.safe_load(f)
                sources = sources_data.get('sources', [])
            print(f"✅ Loaded {len(sources)} sources from {sources_file}")
        except Exception as e:
            print(f"Error loading sources: {e}", file=sys.stderr)
            sys.exit(1)
    else:
        print(f"Warning: Sources file not found: {sources_file}")

    return categories, sources


def insert_categories(conn: sqlite3.Connection, categories: Dict) -> None:
    """
    Insert categories into database with proper error handling.
    Uses INSERT ... ON CONFLICT DO UPDATE to handle updates gracefully.
    """
    if not categories:
        print("No categories to insert")
        return

    cursor = conn.cursor()
    inserted_count = 0

    for cat_id, cat_data in categories.items():
        if not isinstance(cat_data, dict) or 'name' not in cat_data:
            print(f"Warning: Invalid category data for ID {cat_id}", file=sys.stderr)
            continue

        try:
            cursor.execute("""
                INSERT INTO categories (id, name, enabled, created_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    name = excluded.name,
                    enabled = excluded.enabled
            """, (
                int(cat_id),
                cat_data['name'],
                parse_boolean(cat_data.get('enabled', True))
            ))
            inserted_count += 1
        except Exception as e:
            print(f"Error inserting category {cat_id}: {e}", file=sys.stderr)

    conn.commit()
    print(f"✅ Inserted/updated {inserted_count} categories")


def insert_sources(conn: sqlite3.Connection, sources: List[Dict]) -> None:
    """
    Insert sources into database with proper error handling.
    Uses INSERT ... ON CONFLICT DO UPDATE to handle updates gracefully.
    """
    if not sources:
        print("No sources to insert")
        return

    cursor = conn.cursor()
    inserted_count = 0

    for source in sources:
        if not isinstance(source, dict):
            print(f"Warning: Invalid source data: {source}", file=sys.stderr)
            continue

        # Validate required fields
        required_fields = ['id', 'title', 'xml_url', 'category_id']
        if not all(field in source for field in required_fields):
            print(f"Warning: Missing required fields in source: {source.get('id', 'unknown')}", file=sys.stderr)
            continue

        try:
            cursor.execute("""
                INSERT INTO sources (
                    id, title, xml_url, html_url, category_id, enabled,
                    fetch_interval_minutes, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    title = excluded.title,
                    xml_url = excluded.xml_url,
                    html_url = excluded.html_url,
                    category_id = excluded.category_id,
                    enabled = excluded.enabled,
                    fetch_interval_minutes = excluded.fetch_interval_minutes
                -- Preserve operational metadata: etag, last_modified, last_success_at,
                -- last_error_at, error_count, created_at
            """, (
                source['id'],
                source['title'],
                source['xml_url'],
                source.get('html_url'),
                source['category_id'],
                parse_boolean(source.get('enabled', True)),
                source.get('fetch_interval_minutes', 60)
            ))
            inserted_count += 1
        except Exception as e:
            print(f"Error inserting source {source.get('id', 'unknown')}: {e}", file=sys.stderr)

    conn.commit()
    print(f"✅ Inserted/updated {inserted_count} sources")


def verify_database(db_path: str) -> None:
    """
    Verify database structure and data integrity.
    """
    print(f"\n📊 Verifying database: {db_path}")

    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()

            # Check table existence
            cursor.execute("""
                SELECT name FROM sqlite_master
                WHERE type='table' AND name IN ('categories', 'sources', 'urls')
                ORDER BY name
            """)
            tables = [row[0] for row in cursor.fetchall()]
            print(f"✅ Tables found: {', '.join(tables)}")

            # Check foreign key constraints
            cursor.execute("PRAGMA foreign_key_check")
            fk_violations = cursor.fetchall()
            if fk_violations:
                print(f"❌ Foreign key violations: {len(fk_violations)}")
                for violation in fk_violations:
                    print(f"   {violation}")
            else:
                print("✅ Foreign key constraints OK")

            # Count records
            for table in ['categories', 'sources']:
                if table in tables:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    count = cursor.fetchone()[0]
                    print(f"✅ {table}: {count} records")

    except Exception as e:
        print(f"Error verifying database: {e}", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(
        description='Initialize Phase 16 URL Collection database'
    )
    parser.add_argument(
        '--db',
        default='db/rss.db',
        help='Path to SQLite database file (default: db/rss.db)'
    )
    parser.add_argument(
        '--config-dir',
        default='config',
        help='Directory containing YAML configuration files (default: config)'
    )
    parser.add_argument(
        '--schema',
        default='scripts/schema.sql',
        help='Path to schema SQL file (default: scripts/schema.sql)'
    )
    parser.add_argument(
        '--verify-only',
        action='store_true',
        help='Only verify existing database, do not initialize'
    )

    args = parser.parse_args()

    print("🚀 Phase 16 Database Initialization")
    print(f"Database: {args.db}")
    print(f"Config directory: {args.config_dir}")
    print(f"Schema file: {args.schema}")

    if args.verify_only:
        verify_database(args.db)
        return

    # 1. Create database schema
    execute_schema(args.db, args.schema)

    # 2. Load configuration
    categories, sources = load_yaml_config(args.config_dir)

    # 3. Insert data
    try:
        with sqlite3.connect(args.db) as conn:
            insert_categories(conn, categories)
            insert_sources(conn, sources)
    except Exception as e:
        print(f"Error during data insertion: {e}", file=sys.stderr)
        sys.exit(1)

    # 4. Verify results
    verify_database(args.db)

    print(f"\n🎉 Database initialization completed successfully!")
    print(f"Database ready at: {args.db}")


if __name__ == '__main__':
    main()