"""
Phase 9 URL-to-Markdown Crawler - Main Entry Point

Main application entry point for the URL-to-Markdown crawler system.
"""

import argparse
import sys
import os
import logging
from pathlib import Path

from src.config import Config
from src.input.sqlite_reader import SQLiteReader
from src.crawl.web_crawler import WebCrawler
from src.llm.api_client import LLMClient
from src.llm.prompt_loader import PromptLoader
from src.storage.raw_storage import RawStorage
from src.storage.processed_storage import ProcessedStorage
from src.storage.event_storage import EventStorage
from src.storage.progress_storage import ProgressStorage
from src.coordinator.process_scheduler import ProcessScheduler
from src.analytics.progress_reporter import ProgressReporter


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
        logger.info(f"CLI arguments: confidence={args.confidence}, dry_run={args.dry_run}, limit={args.limit}")
        
        # Apply CLI overrides with priority over environment variables
        final_confidence_filter = args.confidence or config.DEFAULT_CONFIDENCE_FILTER
        logger.info(f"Final confidence filter: {final_confidence_filter}")
        
        if args.dry_run:
            logger.info("Running in DRY-RUN mode - no actual processing will occur")
            logger.info("Would process articles with configuration above")
            logger.info("DRY-RUN completed successfully")
            return
        
        if args.limit:
            logger.info(f"Processing limit: {args.limit} articles")
            
        # TODO: Initialize components with dependency injection
        logger.info("Initializing components...")
        
        # TODO: Implement main processing logic
        logger.info("Main processing logic - To be implemented")
        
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
