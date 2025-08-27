#!/usr/bin/env python3
"""
Disable consistently failing RSS sources using intelligent error classification.

Uses the smart disable logic from health_utils with differentiated thresholds:
- Permanent errors (404, 410, NXDOMAIN): 3 days, 2 attempts
- Temporary errors (timeout, 5xx): 14 days, 5 attempts  
- Auth errors: flagged for manual review (not auto-disabled)

This replaces the old simple error counting with intelligent classification.
"""

import argparse
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import health_utils


def main():
    parser = argparse.ArgumentParser(description="Disable failing RSS sources using intelligent error classification")
    parser.add_argument("--db", default=os.environ.get("DB_PATH", "data/rss.db"), help="Path to SQLite DB")
    parser.add_argument("--temp-days", type=int, default=14, help="Lookback window for temporary errors (days)")
    parser.add_argument("--temp-attempts", type=int, default=5, help="Minimum attempts for temporary errors")
    parser.add_argument("--perm-days", type=int, default=3, help="Lookback window for permanent errors (days)")  
    parser.add_argument("--perm-attempts", type=int, default=2, help="Minimum attempts for permanent errors")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be disabled without making changes")
    args = parser.parse_args()

    if args.dry_run:
        print("🔍 DRY RUN MODE - No sources will be disabled")
    
    print(f"📊 Using intelligent error classification:")
    print(f"   - Permanent errors: {args.perm_days} days, {args.perm_attempts} attempts")
    print(f"   - Temporary errors: {args.temp_days} days, {args.temp_attempts} attempts")
    print(f"   - Auth errors: flagged for manual review")
    
    if not args.dry_run:
        # Use the intelligent disable function from health_utils
        result = health_utils.disable_consistently_failing_sources(
            days=args.temp_days,
            min_attempts=args.temp_attempts,
            db_path=args.db,
            perm_error_days=args.perm_days,
            perm_error_attempts=args.perm_attempts
        )
        
        print("\n✅ Results:")
        print(f"   - Permanent errors disabled: {result['permanent_disabled']}")
        print(f"   - Temporary errors disabled: {result['temporary_disabled']}")
        print(f"   - Auth errors flagged: {result['auth_flagged']}")
        print(f"   - Total considered: {result['total_considered']}")
        
        if result['auth_flagged'] > 0:
            print(f"\n⚠️  {result['auth_flagged']} sources have auth errors - manual review recommended")
    else:
        print("\n🚫 Dry run mode - no changes made")
        print("   Remove --dry-run to actually disable sources")


if __name__ == "__main__":
    main()

