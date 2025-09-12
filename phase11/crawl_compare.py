"""
Phase 11 Profile Comparison Tool
Main orchestrator using Parameter Injection Architecture:
Database → URLs → ContentEngine → Config → Crawler → Results → Markdown Files + Stats
"""

import asyncio
import argparse
import sys
import time
import logging
import os
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Warning: python-dotenv not installed. Environment variables from .env will not be loaded.")

from src.sqlite_reader import SQLiteReader
from src.profile_loader import ProfileLoader  
from src.content_engine import ContentEngine
from src.crawler import WebCrawler
from src.models import URLRecord, ExtractionResult
from src.constants import (
    DEFAULT_SAMPLE_SIZE, 
    DEFAULT_VARIANT, 
    DEFAULT_RESULT_FILTER,
    LOG_FORMAT,
    TERMINAL_SUMMARY_MAX_FILES,
    RESULTS_DIR,
)


class CrawlCompareRunner:
    """Main orchestrator for profile-based crawling comparison."""
    
    def __init__(self):
        """Initialize all components."""
        # Setup logging
        self._setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # Initialize components
        self.profile_loader = ProfileLoader()
        self.content_engine = ContentEngine()
        # Allow RESULTS_DIR override via environment
        results_dir_override = os.getenv('RESULTS_DIR')
        self.results_dir = Path(results_dir_override) if results_dir_override else Path(RESULTS_DIR)
        
        # Create results directory if it doesn't exist
        self.results_dir.mkdir(parents=True, exist_ok=True)
        self.logger.info(f"Initialized CrawlCompareRunner with results dir: {self.results_dir}")
    
    def _setup_logging(self) -> None:
        """Setup logging configuration."""
        # Resolve log level from environment (default INFO)
        env_level = os.getenv('LOG_LEVEL', 'INFO').upper()
        level = getattr(logging, env_level, logging.INFO)
        logging.basicConfig(
            level=level,
            format=LOG_FORMAT,
            handlers=[
                logging.StreamHandler(sys.stdout)
            ]
        )
        # Set crawl4ai logging to WARNING to reduce noise
        logging.getLogger('crawl4ai').setLevel(logging.WARNING)
    
    async def run_comparison(
        self,
        sample_size: Optional[int] = None,
        article_ids: Optional[List[int]] = None,
        profile_names: Optional[List[str]] = None,
        variant_names: Optional[List[str]] = None,
        include_metadata: bool = True
    ) -> None:
        """
        Run profile comparison with specified parameters.
        
        Args:
            sample_size: Number of random articles to process (mutually exclusive with article_ids)
            article_ids: Specific article IDs to process (mutually exclusive with sample_size)
            profile_names: Specific profiles to use (None for auto-selection)
            variant_names: Variants to test (defaults to [DEFAULT_VARIANT])
            include_metadata: Whether to include database metadata in markdown headers
        """
        # Apply defaults
        if sample_size is None and article_ids is None:
            sample_size = DEFAULT_SAMPLE_SIZE
        
        if variant_names is None:
            variant_names = [DEFAULT_VARIANT]
        
        # Log configuration
        self.logger.info(f"Starting comparison with configuration:")
        self.logger.info(f"  Mode: {'Specific IDs' if article_ids else f'Random Sample ({sample_size})'}")
        self.logger.info(f"  Profiles: {profile_names if profile_names else 'Auto-selection'}")
        self.logger.info(f"  Variants: {', '.join(variant_names)}")
        self.logger.info(f"  Include metadata: {include_metadata}")
        
        print("🚀 Phase 11 Profile Comparison Tool")
        print(f"📊 Mode: {'Specific IDs' if article_ids else f'Random Sample ({sample_size})'}") 
        print(f"📝 Profiles: {profile_names if profile_names else 'Auto-selection'}")
        print(f"⚙️  Variants: {', '.join(variant_names)}")
        print()
        
        # Load URLs from database
        print("📖 Loading URLs from Phase 8 database...")
        self.logger.info("Loading URLs from Phase 8 database")
        url_records = await self._load_urls(sample_size, article_ids)
        
        if not url_records:
            print("❌ No URLs found with the specified criteria")
            self.logger.error("No URLs found with the specified criteria")
            return
        
        print(f"✅ Loaded {len(url_records)} URL(s)")
        self.logger.info(f"Successfully loaded {len(url_records)} URLs")
        print()
        
        # Generate extraction tasks
        tasks = self._generate_extraction_tasks(url_records, profile_names, variant_names)
        print(f"🔄 Generated {len(tasks)} extraction task(s)")
        self.logger.info(f"Generated {len(tasks)} extraction tasks")
        print()
        
        # Execute crawling with progress tracking
        self.logger.info("Starting crawling tasks execution")
        results = await self._execute_crawling_tasks(tasks)
        
        # Save results and display summary
        await self._save_results_and_display_summary(results, url_records, include_metadata)
    
    async def _load_urls(
        self,
        sample_size: Optional[int],
        article_ids: Optional[List[int]]
    ) -> List[URLRecord]:
        """Load URLs from Phase 8 database."""
        try:
            with SQLiteReader() as reader:
                if article_ids:
                    # Load specific articles by ID
                    all_records = []
                    for article_id in article_ids:
                        records = reader.query_by_id(article_id)
                        all_records.extend(records)
                    return all_records
                else:
                    # Load random sample
                    return reader.query_sample(
                        result=DEFAULT_RESULT_FILTER,
                        limit=sample_size
                    )
        except Exception as e:
            print(f"❌ Database error: {e}")
            self.logger.error(f"Database error occurred: {e}")
            return []
    
    def _generate_extraction_tasks(
        self,
        url_records: List[URLRecord],
        profile_names: Optional[List[str]],
        variant_names: List[str]
    ) -> List[Tuple[URLRecord, str, str]]:
        """Generate extraction tasks (URL, profile_name, variant_name)."""
        tasks = []
        
        for url_record in url_records:
            # Determine profiles to use
            if profile_names:
                # Use specified profiles
                profiles_to_use = profile_names
            else:
                # Auto-select profile
                profile = self.profile_loader.get_matching_profile(url_record.url)
                profiles_to_use = [profile.site]
            
            # Generate tasks for each profile x variant combination
            for profile_name in profiles_to_use:
                for variant_name in variant_names:
                    tasks.append((url_record, profile_name, variant_name))
        
        return tasks
    
    async def _execute_crawling_tasks(
        self,
        tasks: List[Tuple[URLRecord, str, str]]
    ) -> List[ExtractionResult]:
        """Execute crawling tasks with progress tracking."""
        results = []
        
        async with WebCrawler() as crawler:
            for i, (url_record, profile_name, variant_name) in enumerate(tasks, 1):
                print(f"🔍 [{i}/{len(tasks)}] Processing: {url_record.domain} ({profile_name}/{variant_name})")
                
                try:
                    # Get profile and variant
                    profile = (self.profile_loader.get_profile_by_name(profile_name) or 
                             self.profile_loader.get_matching_profile(url_record.url))
                    variant = self.profile_loader.get_variant(variant_name)
                    
                    # Generate configuration using ContentEngine (Parameter Injection)
                    config = self.content_engine.build_crawler_config(profile, variant)
                    
                    # Execute crawl with pre-built config
                    result = await crawler.fetch_with_config(
                        url=url_record.url,
                        config=config,
                        profile=profile,
                        variant=variant
                    )
                    
                    # Display result summary
                    print(f"   {result.get_terminal_summary()}")
                    
                    # Log success
                    self.logger.info(f"Successfully processed {url_record.domain} with {profile_name}/{variant_name}")
                    
                    results.append(result)
                    
                except Exception as e:
                    print(f"   ❌ Error: {str(e)}")
                    
                    # Log error
                    self.logger.error(f"Error processing {url_record.domain} with {profile_name}/{variant_name}: {str(e)}")
                    
                    # Create error result
                    error_result = ExtractionResult(
                        url=url_record.url,
                        profile=profile_name,
                        variant=variant_name,
                        success=False,
                        error_message=str(e)
                    )
                    results.append(error_result)
        
        return results
    
    async def _save_results_and_display_summary(
        self,
        results: List[ExtractionResult],
        url_records: List[URLRecord],
        include_metadata: bool
    ) -> None:
        """Save markdown files and display final summary."""
        print("\n💾 Saving results...")
        
        # Create URL record lookup for filename generation
        url_record_map = {record.url: record for record in url_records}
        
        saved_files = []
        success_count = 0
        
        for result in results:
            if result.success and result.content:
                url_record = url_record_map.get(result.url)
                if url_record:
                    filename = result.get_filename(url_record)
                    file_path = self.results_dir / filename
                    
                    # Generate markdown with optional metadata header
                    full_content = result.get_full_markdown_content(url_record, include_metadata)
                    
                    # Save markdown content
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(full_content)
                    
                    saved_files.append(filename)
                    success_count += 1
        
        # Log summary
        self.logger.info(f"Extraction completed: {success_count}/{len(results)} successful, {len(saved_files)} files saved")
        
        # Display final summary
        print(f"\n📊 Final Summary:")
        print(f"   ✅ Successful extractions: {success_count}/{len(results)}")
        print(f"   📁 Files saved: {len(saved_files)}")
        print(f"   📂 Output directory: {self.results_dir}")
        
        if saved_files:
            print(f"\n📄 Generated files:")
            for filename in saved_files[:TERMINAL_SUMMARY_MAX_FILES]:  # Show first N files
                print(f"   • {filename}")
            if len(saved_files) > TERMINAL_SUMMARY_MAX_FILES:
                print(f"   ... and {len(saved_files) - TERMINAL_SUMMARY_MAX_FILES} more files")


def parse_arguments() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Phase 11 Profile Comparison Tool - Compare different extraction profiles",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python crawl_compare.py --sample 10                        # Basic usage (auto profiles, v1 variant, with metadata)
  python crawl_compare.py --ids 123,456,789                  # Process specific articles
  python crawl_compare.py --sample 5 --profiles medium,generic --variants v1,v2
  python crawl_compare.py --ids 123 --profiles medium --variants experimental
  python crawl_compare.py --ids 123 --profiles raw --no-metadata  # Raw content without database metadata
        """
    )
    
    # Mutually exclusive group for sample vs specific IDs
    url_group = parser.add_mutually_exclusive_group()
    url_group.add_argument(
        '--sample',
        type=int,
        default=DEFAULT_SAMPLE_SIZE,
        help=f'Number of random articles to process (default: {DEFAULT_SAMPLE_SIZE})'
    )
    url_group.add_argument(
        '--ids',
        type=str,
        help='Comma-separated list of specific article IDs to process (e.g., "123,456,789")'
    )
    
    # Optional profile and variant specification
    parser.add_argument(
        '--profiles',
        type=str,
        help='Comma-separated list of profiles to use (e.g., "medium,generic"). If not specified, profiles are auto-selected based on URL domains.'
    )
    parser.add_argument(
        '--variants',
        type=str,
        default=DEFAULT_VARIANT,
        help=f'Comma-separated list of variants to test (default: {DEFAULT_VARIANT})'
    )
    
    # Metadata inclusion control
    parser.add_argument(
        '--no-metadata',
        action='store_true',
        help='Disable database metadata headers in markdown files (by default, metadata is included)'
    )
    
    return parser.parse_args()


async def main():
    """Main entry point."""
    args = parse_arguments()
    
    try:
        # Parse comma-separated arguments
        article_ids = None
        if args.ids:
            article_ids = [int(id.strip()) for id in args.ids.split(',')]
        
        profile_names = None
        if args.profiles:
            profile_names = [name.strip() for name in args.profiles.split(',')]
        
        variant_names = [name.strip() for name in args.variants.split(',')]
        
        # Initialize and run comparison
        runner = CrawlCompareRunner()
        await runner.run_comparison(
            sample_size=args.sample if not args.ids else None,
            article_ids=article_ids,
            profile_names=profile_names,
            variant_names=variant_names,
            include_metadata=not args.no_metadata  # Invert the no_metadata flag
        )
        
    except KeyboardInterrupt:
        print("\n🛑 Process interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
