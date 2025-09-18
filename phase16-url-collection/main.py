#!/usr/bin/env python3
"""
Main controller for Phase 16 URL Collection Module

Orchestrates the complete RSS fetching pipeline:
1. Load configuration from environment and YAML files
2. Initialize database and logging systems
3. Fetch RSS feeds in parallel by category with health monitoring
4. Store results with deduplication and metrics collection
5. Generate comprehensive execution reports
"""

import argparse
import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Dict, List

# Add lib directory to path for imports
sys.path.insert(0, str(Path(__file__).parent / 'lib'))

from lib.config import load_config
from lib.db import DatabaseManager
from lib.fetcher import fetch_all_categories, RSSFetcher
from lib.models import Source
from lib.logging_config import setup_logging, get_logger
from lib.metrics import MetricsCollector, create_fetch_metrics
from lib.source_health import HealthManager


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Phase 16 URL Collection Pipeline',
        formatter_class=argparse.ArgumentDefaultsHelpFormatter
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Simulate execution without writing to database'
    )

    parser.add_argument(
        '--db',
        default='db/rss.db',
        help='SQLite database path'
    )

    parser.add_argument(
        '--config-dir',
        default='config',
        help='Configuration files directory'
    )

    parser.add_argument(
        '--log-level',
        default='INFO',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        help='Logging level'
    )

    parser.add_argument(
        '--concurrency-per-category',
        type=int,
        default=1,
        help='Maximum concurrent fetches per category'
    )

    parser.add_argument(
        '--timeout',
        type=int,
        default=30,
        help='HTTP request timeout in seconds'
    )

    parser.add_argument(
        '--perf-output',
        help='Output path for performance metrics JSON file'
    )

    parser.add_argument(
        '--debug-mode',
        action='store_true',
        help='Enable debug mode with raw response logging'
    )

    parser.add_argument(
        '--health-report',
        help='Output path for source health report JSON file'
    )

    return parser.parse_args()


async def group_sources_by_category(db: DatabaseManager) -> Dict[int, List[Source]]:
    """
    Group enabled sources by their categories.

    Args:
        db: Database manager instance

    Returns:
        Dict mapping category_id to list of enabled sources
    """
    logger = get_logger("phase16.grouper")

    # Get all enabled categories
    enabled_categories = await db.get_enabled_categories()

    if not enabled_categories:
        logger.warning("No enabled categories found")
        return {}

    logger.info(f"Found {len(enabled_categories)} enabled categories")

    # Group sources by category
    sources_by_category = {}
    total_sources = 0

    for category in enabled_categories:
        sources = await db.get_enabled_sources_by_category(category.id)
        if sources:
            sources_by_category[category.id] = sources
            total_sources += len(sources)
            logger.info(f"Category {category.id} ({category.name}): {len(sources)} sources")
        else:
            logger.warning(f"Category {category.id} ({category.name}): no enabled sources")

    logger.info(f"Total enabled sources: {total_sources}")
    return sources_by_category


async def process_fetch_results(db: DatabaseManager,
                               results_by_category: Dict[int, List],
                               dry_run: bool = False,
                               metrics: MetricsCollector = None,
                               health_manager: HealthManager = None) -> Dict[str, int]:
    """
    Process fetch results and update database with metrics and health tracking.

    Args:
        db: Database manager instance
        results_by_category: Fetch results grouped by category
        dry_run: If True, don't write to database
        metrics: Metrics collector instance
        health_manager: Health manager instance

    Returns:
        Statistics dictionary
    """
    logger = get_logger("phase16.processor")
    stats = {
        'total_sources': 0,
        'successful_fetches': 0,
        'failed_fetches': 0,
        'cached_responses': 0,  # 304 Not Modified
        'total_urls': 0,
        'inserted_urls': 0,
        'skipped_urls': 0
    }

    for category_id, fetch_results in results_by_category.items():
        logger.info(f"Processing {len(fetch_results)} results for category {category_id}")

        for result in fetch_results:
            stats['total_sources'] += 1

            # Record metrics if available
            if metrics and result.fetch_duration is not None:
                # Create synthetic timestamps based on fetch_duration
                end_time = time.time()
                start_time = end_time - result.fetch_duration

                fetch_metrics = create_fetch_metrics(
                    source_id=result.source.id,
                    category_id=category_id,
                    start_time=start_time,
                    end_time=end_time,
                    success=result.success,
                    was_modified=result.was_modified,
                    status_code=result.status_code,
                    error_message=result.error_message,
                    entry_count=result.entry_count,
                    response_size=0  # Not available in FetchResult
                )
                metrics.record_fetch(fetch_metrics)

            # Update health status if available
            if health_manager:
                if result.success:
                    await health_manager.record_fetch_success(
                        source_id=result.source.id,
                        entry_count=result.entry_count,
                        response_time=result.fetch_duration or 0.0
                    )
                else:
                    await health_manager.record_fetch_failure(
                        source_id=result.source.id,
                        error_message=result.error_message or "Unknown error",
                        error_type=getattr(result, 'error_type', 'unknown')
                    )

            # Process the fetch result
            if result.success:
                if result.was_modified:
                    stats['successful_fetches'] += 1
                    stats['total_urls'] += result.entry_count

                    if not dry_run:
                        # Process the fetch result and update database
                        inserted, skipped = await db.process_fetch_result(result)
                        stats['inserted_urls'] += inserted
                        stats['skipped_urls'] += skipped
                    else:
                        # In dry run mode, just count URLs that would be processed
                        stats['inserted_urls'] += result.entry_count

                else:
                    # 304 Not Modified
                    stats['cached_responses'] += 1

            else:
                stats['failed_fetches'] += 1
                logger.warning(f"Source {result.source.id} failed: {result.error_message}")

    return stats


def print_execution_summary(stats: Dict[str, int], execution_time: float, dry_run: bool = False):
    """
    Print execution summary to console.

    Args:
        stats: Execution statistics
        execution_time: Total execution time in seconds
        dry_run: Whether this was a dry run
    """
    mode = "DRY RUN" if dry_run else "EXECUTION"

    print(f"\n📊 {mode} SUMMARY")
    print("=" * 50)
    print(f"⏱️  Execution time: {execution_time:.2f} seconds")
    print(f"📦 Total sources: {stats['total_sources']}")
    print(f"✅ Successful fetches: {stats['successful_fetches']}")
    print(f"💾 Cached responses (304): {stats['cached_responses']}")
    print(f"❌ Failed fetches: {stats['failed_fetches']}")
    print(f"🔗 Total URLs found: {stats['total_urls']}")
    print(f"➕ URLs inserted: {stats['inserted_urls']}")
    print(f"⏭️  URLs skipped (duplicates): {stats['skipped_urls']}")

    # Calculate success rate
    if stats['total_sources'] > 0:
        success_rate = ((stats['successful_fetches'] + stats['cached_responses']) /
                       stats['total_sources']) * 100
        print(f"📈 Success rate: {success_rate:.1f}%")

    # Performance metrics
    if execution_time > 0 and stats['total_sources'] > 0:
        sources_per_sec = stats['total_sources'] / execution_time
        print(f"🚀 Processing rate: {sources_per_sec:.1f} sources/second")

    if stats['failed_fetches'] > 0:
        print(f"\n⚠️  Check logs for details on {stats['failed_fetches']} failed sources")

    print("=" * 50)


def print_enhanced_execution_summary(stats, dry_run: bool = False):
    """
    Print enhanced execution summary with comprehensive metrics.

    Args:
        stats: ExecutionStats object from metrics collector
        dry_run: Whether this was a dry run
    """
    mode = "DRY RUN" if dry_run else "EXECUTION"

    print(f"\n📊 ENHANCED {mode} SUMMARY")
    print("=" * 60)
    print(f"⏱️  Execution time: {stats.execution_time:.2f} seconds")
    print(f"🎯 SLA compliance: {'✅' if stats.execution_time <= 600 else '❌'} "
          f"(target: ≤600s)")
    print(f"📦 Total sources: {stats.total_sources}")
    print(f"✅ Successful fetches: {stats.successful_fetches}")
    print(f"💾 Cached responses (304): {stats.cached_responses}")
    print(f"❌ Failed fetches: {stats.failed_fetches}")
    print(f"🔗 Total URLs found: {stats.total_urls}")
    print(f"➕ URLs inserted: {stats.inserted_urls}")
    print(f"⏭️  URLs skipped (duplicates): {stats.skipped_urls}")

    # Success rate with target comparison
    success_icon = "✅" if stats.success_rate >= 85 else "❌"
    print(f"📈 Success rate: {stats.success_rate:.1f}% {success_icon} "
          f"(target: ≥85%)")

    # Performance metrics
    print(f"🚀 Processing rate: {stats.sources_per_second:.1f} sources/second")
    print(f"⚡ Avg response time: {stats.avg_response_time:.2f}s")
    print(f"📊 P95 response time: {stats.p95_response_time:.2f}s")
    print(f"📊 P99 response time: {stats.p99_response_time:.2f}s")

    # Category statistics
    if stats.categories_processed > 0:
        print(f"📂 Categories processed: {stats.categories_processed}")

    # Health distribution
    health_total = (stats.healthy_sources + stats.degraded_sources +
                   stats.failing_sources + stats.disabled_sources)
    if health_total > 0:
        print(f"\n🔍 Source health distribution:")
        print(f"   💚 HEALTHY: {stats.healthy_sources}")
        print(f"   💛 DEGRADED: {stats.degraded_sources}")
        print(f"   🧡 FAILING: {stats.failing_sources}")
        print(f"   ❤️ DISABLED: {stats.disabled_sources}")

    # Warnings and recommendations
    warnings = []
    if stats.execution_time > 600:
        warnings.append(f"⚠️  SLA breach: execution time {stats.execution_time:.2f}s > 600s")
    if stats.success_rate < 85:
        warnings.append(f"⚠️  Success rate {stats.success_rate:.1f}% below target (85%)")
    if stats.disabled_sources > 0:
        warnings.append(f"⚠️  {stats.disabled_sources} sources disabled due to repeated failures")

    if warnings:
        print(f"\n🚨 WARNINGS:")
        for warning in warnings:
            print(f"   {warning}")

    if stats.failed_fetches > 0:
        print(f"\n💡 Check logs for details on {stats.failed_fetches} failed sources")

    print("=" * 60)


async def export_health_report(health_report: Dict, file_path: str) -> None:
    """
    Export health report to JSON file.

    Args:
        health_report: Health report dictionary
        file_path: Output file path
    """
    import json
    from pathlib import Path

    try:
        # Ensure directory exists
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)

        # Write JSON with proper formatting
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(health_report, f, indent=2, ensure_ascii=False, default=str)

        logger = get_logger("phase16.main")
        logger.info(f"🏥 Health report exported to {file_path}")

    except Exception as e:
        logger = get_logger("phase16.main")
        logger.error(f"Failed to export health report to {file_path}: {e}")


async def main():
    """Main execution function with comprehensive monitoring and reporting."""
    args = parse_args()

    # Setup comprehensive logging system
    loggers = setup_logging(
        log_level=args.log_level,
        enable_debug_mode=args.debug_mode
    )
    logger = get_logger("phase16.main")

    # Initialize metrics collection
    metrics = MetricsCollector()

    # Log startup information
    mode = "DRY RUN MODE" if args.dry_run else "NORMAL MODE"
    logger.info(f"🚀 Starting Phase 16 URL Collection Pipeline - {mode}")
    logger.info(f"Database: {args.db}")
    logger.info(f"Config directory: {args.config_dir}")
    logger.info(f"Concurrency per category: {args.concurrency_per_category}")
    logger.info(f"HTTP timeout: {args.timeout}s")
    logger.info(f"Debug mode: {'enabled' if args.debug_mode else 'disabled'}")

    try:
        # Load configuration
        logger.info("📋 Loading configuration...")
        config = load_config(
            config_dir=args.config_dir,
            db_path=args.db
        )

        # Initialize database manager
        logger.info("🗄️  Initializing database...")
        db = DatabaseManager(args.db)

        # Initialize health manager
        logger.info("🔍 Initializing health manager...")
        health_manager = HealthManager(db_manager=db)
        await health_manager.initialize_from_database()

        # Group sources by category with health filtering
        logger.info("📊 Grouping sources by category...")
        all_sources_by_category = await group_sources_by_category(db)

        # Filter sources based on health status
        filtered_sources_by_category = {}
        total_filtered = 0

        for category_id, sources in all_sources_by_category.items():
            source_ids = [s.id for s in sources]
            enabled_source_ids = health_manager.get_enabled_sources(source_ids)

            enabled_sources = [s for s in sources if s.id in enabled_source_ids]
            if enabled_sources:
                filtered_sources_by_category[category_id] = enabled_sources
                total_filtered += len(enabled_sources)

        if not filtered_sources_by_category:
            logger.error("No enabled sources found after health filtering. Check configuration.")
            return 1

        logger.info(f"Health filtering: {total_filtered} sources enabled for processing")

        # Initialize RSS fetcher
        logger.info("🌐 Initializing RSS fetcher...")
        fetcher = RSSFetcher(timeout=args.timeout)

        # Fetch all categories in parallel with monitoring
        logger.info("🔄 Starting parallel RSS fetching with health monitoring...")
        results_by_category = await fetch_all_categories(
            sources_by_category=filtered_sources_by_category,
            concurrency_per_category=args.concurrency_per_category,
            fetcher=fetcher
        )

        # Process results and update database
        logger.info("💾 Processing fetch results...")
        stats = await process_fetch_results(
            db, results_by_category, args.dry_run, metrics, health_manager
        )

        # Generate comprehensive execution statistics
        execution_stats = metrics.generate_execution_stats(
            inserted_urls=stats['inserted_urls'],
            skipped_urls=stats['skipped_urls']
        )

        # Print summary with enhanced metrics
        print_enhanced_execution_summary(execution_stats, args.dry_run)

        # Log performance summary to structured logs
        metrics.log_performance_summary()

        # Export performance metrics if requested
        if args.perf_output:
            metrics.export_to_json(args.perf_output)

        # Generate and export health report if requested
        if args.health_report:
            health_report = await health_manager.generate_health_report()
            await export_health_report(health_report, args.health_report)

        # Log completion
        logger.info(f"✅ Pipeline completed successfully in {execution_stats.execution_time:.2f} seconds")

        # Check SLA compliance
        if execution_stats.execution_time > 600:  # 10 minutes
            logger.warning(f"⚠️  SLA breach: execution time {execution_stats.execution_time:.2f}s > 600s")

        if execution_stats.success_rate < 85:
            logger.warning(f"⚠️  Success rate {execution_stats.success_rate:.1f}% below target (85%)")

        return 0

    except KeyboardInterrupt:
        logger.info("⏹️  Pipeline interrupted by user")
        return 130
    except Exception as e:
        logger.error(f"💥 Pipeline failed with error: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    try:
        # Ensure we're using asyncio correctly
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\n⏹️  Interrupted by user")
        sys.exit(130)