#!/usr/bin/env python3
"""
Export URL lists from Phase 8 SQLite via sqlite_reader.py.

Usage examples:
  export DB_PATH=/path/to/phase8/data/index.db
  python3 scripts/export_urls.py --result relevant --limit 100 \
      --out phase11-data/urls/relevant.txt

  # From explicit IDs file (first column is ID)
  python3 scripts/export_urls.py --ids ids.txt --out phase11-data/urls/custom.txt
"""

import os
import argparse
from pathlib import Path
from typing import List

from sqlite_reader import SQLiteReader


def write_list(path: Path, pairs: List[tuple[int, str]]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8') as f:
        for _id, url in pairs:
            f.write(f"{_id}\t{url}\n")


def export_by_result(db_path: str, result: str, limit: int, out_path: Path):
    with SQLiteReader(db_path) as r:
        rows = r.query_sample(result=result, limit=limit)
    write_list(out_path, [(u.id, u.url) for u in rows])
    print(f"✅ Wrote {len(rows)} URLs → {out_path}")


def export_by_ids(db_path: str, ids_file: Path, out_path: Path):
    ids = []
    with ids_file.open('r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                ids.append(int(line.split()[0]))
            except ValueError:
                continue
    pairs = []
    with SQLiteReader(db_path) as r:
        for _id in ids:
            rows = r.query_by_id(_id)
            if rows:
                pairs.append((_id, rows[0].url))
    write_list(out_path, pairs)
    print(f"✅ Wrote {len(pairs)} URLs (from IDs) → {out_path}")


def main():
    parser = argparse.ArgumentParser(description='Export URL lists from Phase 8 SQLite DB')
    parser.add_argument('--db', help='SQLite DB path (default from DB_PATH env)')
    parser.add_argument('--result', choices=['relevant', 'irrelevant', 'uncertain', 'error'],
                        help='Filter by result label (mutually exclusive with --ids)')
    parser.add_argument('--limit', type=int, default=100, help='Limit when using --result (default: 100)')
    parser.add_argument('--ids', type=Path, help='Path to file containing IDs (one per line)')
    parser.add_argument('--out', type=Path, required=True, help='Output file path (id\turl per line)')
    args = parser.parse_args()

    db_path = args.db or os.getenv('DB_PATH')
    if not db_path:
        raise SystemExit('DB_PATH is not set and --db not provided')
    if not Path(db_path).exists():
        raise SystemExit(f'Database file not found: {db_path}')

    if bool(args.result) == bool(args.ids):
        raise SystemExit('Provide exactly one of --result or --ids')

    if args.result:
        default_name = f"phase11-data/urls/{args.result}.txt"
        out_path = args.out or Path(default_name)
        export_by_result(db_path, args.result, args.limit, out_path)
    else:
        export_by_ids(db_path, args.ids, args.out)


if __name__ == '__main__':
    main()

