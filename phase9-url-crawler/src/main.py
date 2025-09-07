"""
Phase 9 URL-to-Markdown Crawler - Main Entry Point

Main application entry point for the URL-to-Markdown crawler system.
"""

import argparse
import sys
import os
from pathlib import Path

# Add the src directory to Python path for imports
sys.path.insert(0, str(Path(__file__).parent))

from input.sqlite_reader import SQLiteReader
from crawl.web_crawler import WebCrawler
from llm.api_client import LLMClient
from llm.prompt_loader import PromptLoader
from storage.raw_storage import RawStorage
from storage.processed_storage import ProcessedStorage
from storage.event_storage import EventStorage
from storage.progress_storage import ProgressStorage
from coordinator.process_scheduler import ProcessScheduler
from analytics.progress_reporter import ProgressReporter


def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description="Phase 9 URL-to-Markdown Crawler"
    )
    parser.add_argument(
        "--confidence", 
        choices=["high", "medium", "low"],
        default="high",
        help="Confidence level filter (default: high)"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Dry run mode - show what would be processed without actual execution"
    )
    parser.add_argument(
        "--limit",
        type=int,
        help="Limit number of articles to process (for testing)"
    )
    
    return parser.parse_args()


def main():
    """Main application entry point"""
    try:
        args = parse_arguments()
        
        # TODO: Load configuration from environment variables
        # TODO: Initialize all components
        # TODO: Set up logging
        # TODO: Run the main processing loop
        
        print(f"Phase 9 URL-to-Markdown Crawler starting...")
        print(f"Configuration: confidence={args.confidence}, dry_run={args.dry_run}")
        
        if args.limit:
            print(f"Processing limit: {args.limit} articles")
            
        # TODO: Implement main processing logic
        print("Main processing logic - To be implemented")
        
        print("Phase 9 processing completed successfully")
        
    except KeyboardInterrupt:
        print("\nProcess interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()