"""
Phase 6 Step Writers - Backward Compatibility Facade

This module provides backward-compatible exports for the refactored step writers.
All functionality has been moved to dedicated modules but imports remain stable.

Refactored modules:
- step1_writer.py: Step 1 JSON output
- step2_writer.py: Step 2 JSONL output with crawling orchestration  
- step3_writer.py: Step 3 project analysis output
- dedup.py: Per-run article deduplication
- reuse.py: Record reuse and cross-run index integration
- processing.py: Single article processing
- metadata.py: Step 2 metadata construction
"""
from __future__ import annotations
from typing import Optional

# Re-export main step writers for backward compatibility
from .step1_writer import write_step1
from .step2_writer import (
    write_step2 as _write_step2_impl,
    write_step2_dryrun,
    get_content_root,
    get_empty_content_path,
    ensure_empty_placeholder,
)
from .step3_writer import write_step3 as _write_step3_impl
from ..utils.event_logger import EventLogger

# Re-export helper functions that may be used externally
from .dedup import deduplicate_articles
from .processing import process_single_article as _process_single_article_impl

# Re-export constants for backward compatibility
from ..core.contracts import EMPTY_SHA256

# Re-export utility functions used by tests
from ..utils.timezone import now_utc_iso, compact_ts

# Legacy imports - preserved for any existing code
import logging
logger = logging.getLogger(__name__)

# All functionality is now available through the dedicated modules
# but this facade maintains the original import paths for stability

# Backward-compatible wrappers to preserve legacy signatures and test hooks
import os as _os


def write_step2(out_dir, run_id, paramhash6, schema_version, input_file, items_step1, dry_run=False, logger: Optional[EventLogger] = None):
    """Backward-compatible wrapper that preserves now_utc_iso() patching in tests."""
    # Use the facade's now_utc_iso so tests can patch src.phase6.writers.step_writers.now_utc_iso
    generated_at = now_utc_iso()
    return _write_step2_impl(
        out_dir, run_id, paramhash6, schema_version, input_file, items_step1, dry_run=dry_run, generated_at=generated_at, logger=logger
    )


def write_step3(out_dir, run_id, paramhash6, schema_version, input_file, event_logger: Optional[EventLogger] = None):
    """Backward-compatible wrapper to preserve deterministic timestamps in tests."""
    generated_at = now_utc_iso()
    return _write_step3_impl(out_dir, run_id, paramhash6, schema_version, input_file, generated_at=generated_at, event_logger=event_logger)


def process_single_article(item, fetcher, extractor, generated_at, existing_record=None, index_entry=None):
    """Backward-compatible wrapper to preserve legacy 4-arg signature used by tests.

    Fills crawl_method from CRAWL_MODE and content_root from get_content_root().
    """
    crawl_method = _os.getenv("CRAWL_MODE", "stub")
    content_root = get_content_root()
    return _process_single_article_impl(
        item, fetcher, extractor, generated_at, crawl_method, content_root, existing_record, index_entry
    )
