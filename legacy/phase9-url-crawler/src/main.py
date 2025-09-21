"""
Phase 9 URL-to-Markdown Crawler - Main Entry Point

Main application entry point for the URL-to-Markdown crawler system.
"""

import argparse
import sys
import logging

from src.config import Config
from src.input.sqlite_reader import SQLiteReader
from src.crawl.web_crawler import WebCrawler
from src.llm.api_client import LLMClient
from src.llm.prompt_loader import PromptLoader
from src.storage.raw_storage import RawStorage
from src.storage.processed_storage import ProcessedStorage
from src.storage.event_storage import EventStorage
from src.storage.progress_storage import ProgressStorage
from src.storage.analytics_storage import AnalyticsStorage
from src.coordinator.process_scheduler import ProcessScheduler
from src.analytics.progress_reporter import ProgressReporter


def build_components(config: Config) -> dict:
    """
    Build all components using dependency injection pattern
    
    Args:
        config: Configuration instance
        
    Returns:
        Dictionary of initialized components
    """
    logger = logging.getLogger('phase9.main')
    logger.debug("Building components with dependency injection")
    
    # Input layer
    sqlite_reader = SQLiteReader(db_path=config.DB_PATH, config=config)
    
    # Crawling layer  
    web_crawler = WebCrawler(
        timeout=config.CRAWL_TIMEOUT,
        user_agent=config.CRAWL_USER_AGENT,
        javascript_enabled=config.CRAWL_JAVASCRIPT
    )
    
    # LLM layer
    llm_client = LLMClient(
        provider=config.LLM_PROVIDER,
        model=config.LLM_MODEL,
        temperature=config.LLM_TEMPERATURE,
        max_completion_tokens=config.LLM_MAX_TOKENS,
        api_key=config.get_api_key(config.LLM_PROVIDER)
    )
    
    # Prompt layer
    prompt_loader = PromptLoader(prompts_dir=config.PROMPTS_DIR)
    
    # Storage layer
    raw_storage = RawStorage(output_dir=config.OUTPUT_RAW_DIR)
    processed_storage = ProcessedStorage(output_dir=config.OUTPUT_PROCESSED_DIR)
    
    # Epic 7 observability layer
    event_storage = EventStorage(logs_dir=config.LOGS_DIR, config=config)
    progress_storage = ProgressStorage(storage_path=config.PROGRESS_DB_PATH, config=config)
    analytics_storage = AnalyticsStorage(analytics_dir=config.ANALYTICS_DIR, config=config)
    
    logger.debug("All components built successfully")
    
    return {
        'sqlite_reader': sqlite_reader,
        'web_crawler': web_crawler,
        'llm_client': llm_client,
        'prompt_loader': prompt_loader,
        'raw_storage': raw_storage,
        'processed_storage': processed_storage,
        'event_storage': event_storage,
        'progress_storage': progress_storage,
        'analytics_storage': analytics_storage
    }


def validate_limit(value):
    """Validate --limit argument must be positive."""
    try:
        ivalue = int(value)
        if ivalue <= 0:
            raise argparse.ArgumentTypeError(f"--limit must be greater than 0, got {ivalue}")
        return ivalue
    except ValueError:
        raise argparse.ArgumentTypeError(f"--limit must be a positive integer, got '{value}'")


def parse_arguments():
    """Parse command line arguments with CLI priority over environment variables."""
    parser = argparse.ArgumentParser(
        description="Phase 9 URL-to-Markdown Crawler"
    )
    parser.add_argument(
        "--confidence", 
        nargs='+',
        choices=["high", "medium", "low", "unknown"],
        help="Confidence level filter (overrides DEFAULT_CONFIDENCE_FILTER)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Dry run mode - show what would be processed without actual execution"
    )
    parser.add_argument(
        "--limit",
        type=validate_limit,
        help="Limit number of articles to process (for testing)"
    )
    parser.add_argument(
        "--generate-report",
        action="store_true",
        help="Generate analytics report after processing (Epic 7)"
    )
    
    return parser.parse_args()


def main():
    """Main application entry point"""
    config = None
    logger = None
    
    try:
        args = parse_arguments()
        
        # Load and validate configuration
        config = Config()
        logger = config.setup_logging()
        
        # Validate required configuration (skip DB check in dry-run mode)
        config.validate_required_config(dry_run=args.dry_run)
        
        logger.info("Phase 9 URL-to-Markdown Crawler starting")
        logger.info(f"CLI arguments: confidence={args.confidence}, dry_run={args.dry_run}, limit={args.limit}, generate_report={args.generate_report}")
        
        # Apply CLI overrides with priority over environment variables
        final_confidence_filter = args.confidence or config.DEFAULT_CONFIDENCE_FILTER
        logger.info(f"Final confidence filter: {final_confidence_filter}")
        
        # Handle report generation override
        should_generate_report = args.generate_report or config.REPORT_GENERATION == 'auto'
        
        if args.dry_run:
            logger.info("Running in DRY-RUN mode - no actual processing will occur")
            logger.info("Would process articles with configuration above")
            if should_generate_report:
                logger.info("Would generate report after processing (if enabled)")
            logger.info("DRY-RUN completed successfully")
            return
        
        if args.limit:
            logger.info(f"Processing limit: {args.limit} articles")
            
        # Initialize components with dependency injection
        logger.info("Initializing components...")
        
        # Build components using dependency injection pattern
        components = build_components(config)

        # Handle resume policy for stale processing records (Epic 7)
        # Use .get() to remain backward-compatible with tests that stub minimal components
        progress_storage = components.get('progress_storage')
        if progress_storage is not None:
            stale_count = progress_storage.cleanup_stale_processing(resume_policy="requeue")
            if stale_count > 0:
                logger.info(f"Cleaned up {stale_count} stale processing records from previous run")
        
        # Extract observability components for ProcessScheduler
        scheduler = ProcessScheduler(
            sqlite_reader=components['sqlite_reader'],
            web_crawler=components['web_crawler'],
            llm_client=components.get('llm_client'),
            prompt_loader=components.get('prompt_loader'),
            raw_storage=components.get('raw_storage'),
            processed_storage=components.get('processed_storage'),
            event_storage=components.get('event_storage'),
            progress_storage=components.get('progress_storage'),
            project=config.DEFAULT_PROJECT
        )
        
        # Main processing logic
        logger.info("Starting main processing...")
        
        result_stats = scheduler.process_batch(
            confidence_filter=final_confidence_filter,
            result_filter=config.DEFAULT_RESULT_FILTER,
            limit=args.limit
        )
        
        # Print final statistics
        logger.info("Processing completed successfully")
        logger.info(f"Final statistics: {result_stats}")
        
        # Generate analytics report if requested (Epic 7)
        if should_generate_report and config.REPORT_GENERATION != 'off':
            logger.info("Generating analytics report...")
            try:
                analytics_storage = components.get('analytics_storage')
                if analytics_storage is None:
                    logger.info("AnalyticsStorage component not available; skipping report generation.")
                else:
                    report_path = analytics_storage.generate_daily_report(
                        progress_storage=progress_storage,
                        event_storage=components.get('event_storage')
                    )
                    logger.info(f"Analytics report generated: {report_path}")
            except Exception as e:
                logger.error(f"Failed to generate analytics report: {e}")
                # Report generation failure should not fail the entire process
        
        logger.info("Phase 9 processing completed successfully")
        
    except KeyboardInterrupt:
        if logger:
            logger.warning("Process interrupted by user")
        else:
            print("\nProcess interrupted by user")
        sys.exit(1)
    except Exception as e:
        if logger:
            logger.error(f"Fatal error: {e}")
        else:
            print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
