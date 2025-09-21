#!/usr/bin/env python3
"""
Import RSS sources from OPML into SQLite.

Usage:
  python3 scripts/import_opml.py --opml raw-base/RAW.opml --db data/index.db --update
"""

import argparse
from pathlib import Path

from rss_sources.source_manager import SourceManager
from utils.logging_setup import setup_logging


def main():
    parser = argparse.ArgumentParser(description='Import RSS sources from OPML')
    parser.add_argument('--opml', default='raw-base/RAW.opml', help='OPML file path')
    parser.add_argument('--db', default='data/index.db', help='SQLite DB path')
    parser.add_argument('--update', action='store_true', help='Update existing sources')

    args = parser.parse_args()

    setup_logging()

    # Ensure DB exists
    db_path = Path(args.db)
    if not db_path.exists():
        print(f"❌ DB not found: {db_path}. Run: python3 scripts/init_database.py")
        return

    manager = SourceManager(str(db_path))
    stats = manager.import_from_opml(args.opml, update_existing=args.update)
    print(f"✅ Import done: {stats}")


if __name__ == '__main__':
    main()

