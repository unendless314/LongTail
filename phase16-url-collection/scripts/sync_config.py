#!/usr/bin/env python3
"""
Configuration Sync Script for Phase 16 URL Collection

Synchronizes YAML configuration files with database state.
Ensures that database enabled/disabled states match YAML configuration.

Usage:
    python scripts/sync_config.py --validate-only
    python scripts/sync_config.py --dry-run
    python scripts/sync_config.py
"""

import argparse
import asyncio
import sqlite3
import yaml
from pathlib import Path


def load_yaml_config(config_dir: str) -> tuple:
    """Load YAML configuration files."""
    print("📋 Loading YAML configurations...")

    # Load categories
    categories_file = Path(config_dir) / "categories.yaml"
    with open(categories_file, 'r') as f:
        categories_data = yaml.safe_load(f)
    categories = categories_data['categories']

    # Load sources
    sources_file = Path(config_dir) / "rss-sources.yaml"
    with open(sources_file, 'r') as f:
        sources_data = yaml.safe_load(f)
    sources = sources_data['sources']

    print(f"  📁 Categories: {len(categories)}")
    print(f"  📁 Sources: {len(sources)}")
    print()

    return categories, sources


def sync_database(db_path: str, categories: dict, sources: list, dry_run: bool = False) -> None:
    """Sync YAML configuration to database."""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    try:
        # Sync categories
        print("🔄 Syncing categories...")
        cat_updated = 0
        for category_id, category_data in categories.items():
            cursor = conn.execute("SELECT enabled FROM categories WHERE id = ?", (category_id,))
            row = cursor.fetchone()

            if row is None:
                print(f"  ⚠️  Category {category_id} not found in database, skipping")
                continue

            yaml_enabled = int(category_data.get('enabled', True))
            db_enabled = row['enabled']

            if yaml_enabled != db_enabled:
                action = "ENABLE" if yaml_enabled else "DISABLE"
                print(f"  🔄 Category {category_id} ({category_data['name']}): {action}")

                if not dry_run:
                    conn.execute("UPDATE categories SET enabled = ? WHERE id = ?",
                               (yaml_enabled, category_id))
                cat_updated += 1
            else:
                status = "enabled" if yaml_enabled else "disabled"
                print(f"  ✅ Category {category_id} ({category_data['name']}): already {status}")

        print(f"📁 Categories: {cat_updated}/{len(categories)} updated")
        print()

        # Sync sources
        print("🔄 Syncing sources...")
        src_updated = 0
        for source_data in sources:
            source_id = source_data['id']
            cursor = conn.execute("SELECT enabled FROM sources WHERE id = ?", (source_id,))
            row = cursor.fetchone()

            if row is None:
                print(f"  ⚠️  Source {source_id} not found in database, skipping")
                continue

            yaml_enabled = int(source_data.get('enabled', True))
            db_enabled = row['enabled']

            if yaml_enabled != db_enabled:
                action = "ENABLE" if yaml_enabled else "DISABLE"
                title = source_data['title'][:50] + "..." if len(source_data['title']) > 50 else source_data['title']
                print(f"  🔄 Source {source_id} ({title}): {action}")

                if not dry_run:
                    conn.execute("UPDATE sources SET enabled = ? WHERE id = ?",
                               (yaml_enabled, source_id))
                src_updated += 1
            else:
                status = "enabled" if yaml_enabled else "disabled"
                print(f"  ✅ Source {source_id}: already {status}")

        print(f"📁 Sources: {src_updated}/{len(sources)} updated")
        print()

        # Commit changes
        if not dry_run and (cat_updated > 0 or src_updated > 0):
            conn.commit()
            print("💾 Changes committed to database")

        # Summary
        total_updated = cat_updated + src_updated
        total_items = len(categories) + len(sources)

        print("📊 SYNC SUMMARY")
        print("=" * 30)
        print(f"Total items processed: {total_items}")
        print(f"Items updated: {total_updated}")
        print(f"Items already in sync: {total_items - total_updated}")

        if dry_run:
            print()
            print("💡 Run without --dry-run to apply these changes")
        elif total_updated > 0:
            print()
            print("✅ Configuration sync completed successfully!")
            print("💡 You can now run 'python main.py' with the updated configuration")
        else:
            print()
            print("✅ All configurations were already in sync!")

    except Exception as e:
        print(f"❌ Error during sync: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def validate_sync(db_path: str, config_dir: str) -> bool:
    """Validate that YAML and database are in sync."""
    print("🔍 Validating sync state...")

    categories, sources = load_yaml_config(config_dir)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    try:
        mismatches = 0

        # Check categories
        for category_id, category_data in categories.items():
            cursor = conn.execute("SELECT enabled FROM categories WHERE id = ?", (category_id,))
            row = cursor.fetchone()
            if row:
                yaml_enabled = bool(category_data.get('enabled', True))
                db_enabled = bool(row['enabled'])
                if yaml_enabled != db_enabled:
                    print(f"  ❌ Category {category_id} mismatch: YAML={yaml_enabled}, DB={db_enabled}")
                    mismatches += 1

        # Check sources
        for source_data in sources:
            source_id = source_data['id']
            cursor = conn.execute("SELECT enabled FROM sources WHERE id = ?", (source_id,))
            row = cursor.fetchone()
            if row:
                yaml_enabled = bool(source_data.get('enabled', True))
                db_enabled = bool(row['enabled'])
                if yaml_enabled != db_enabled:
                    print(f"  ❌ Source {source_id} mismatch: YAML={yaml_enabled}, DB={db_enabled}")
                    mismatches += 1

        if mismatches == 0:
            print("  ✅ All configurations are in sync")
            return True
        else:
            print(f"  ⚠️  Found {mismatches} mismatches")
            return False

    finally:
        conn.close()


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Sync YAML configuration with database")
    parser.add_argument("--db", default="db/rss.db", help="Database file path")
    parser.add_argument("--config-dir", default="config", help="Configuration directory")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without applying")
    parser.add_argument("--validate-only", action="store_true", help="Only validate sync state")

    args = parser.parse_args()

    print("🔧 Phase 16 Configuration Sync Tool")
    print("=" * 50)
    print(f"Database: {args.db}")
    print(f"Config directory: {args.config_dir}")
    print(f"Mode: {'VALIDATE' if args.validate_only else 'DRY RUN' if args.dry_run else 'SYNC'}")
    print()

    try:
        # Validate only mode
        if args.validate_only:
            is_synced = validate_sync(args.db, args.config_dir)
            exit(0 if is_synced else 1)

        # Load configurations and sync
        categories, sources = load_yaml_config(args.config_dir)

        # Dry run mode
        if args.dry_run:
            print("🔍 DRY RUN: Analyzing differences...")
            print("(No changes will be applied)")
            print()

        sync_database(args.db, categories, sources, args.dry_run)

    except Exception as e:
        print(f"❌ Error: {e}")
        exit(1)


if __name__ == "__main__":
    main()