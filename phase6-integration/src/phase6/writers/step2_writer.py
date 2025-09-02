"""
Step 2 writer for Phase 6 processing.

Orchestrates crawling, extraction, and content processing with concurrent support.
"""
import gzip
import json
import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Tuple, Optional

from ..core.contracts import EMPTY_SHA256
from ..core.crawler import create_fetcher
from ..core.extract import create_extractor
from ..core.cross_run_index import CrossRunIndex
from ..utils.timezone import compact_ts, now_utc_iso
from ..utils.event_logger import EventLogger

from .dedup import deduplicate_articles
from .reuse import build_existing_records_map, get_reuse_record_and_index_entry, record_reuse_stats
from .processing import process_single_article
from .metadata import (
    Step2Stats,
    build_step2_metadata, 
    build_processing_stats, 
    build_idempotency_stats, 
    build_cross_run_index_stats
)


logger = logging.getLogger(__name__)


def get_content_root() -> str:
    """Get configurable content root path."""
    return os.getenv("CONTENT_ROOT", "data/content")


def get_empty_content_path() -> str:
    """Get path for empty content placeholder."""
    # Import from extract module for consistency
    from ..core.extract import get_empty_content_path as extract_get_empty_path
    return extract_get_empty_path()


def ensure_empty_placeholder() -> None:
    """Ensure empty content placeholder file exists."""
    empty_path = get_empty_content_path()
    p = Path(empty_path)
    if p.exists():
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(p, "wb") as gz:
        gz.write(b"")


def write_step2_dryrun(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    input_file: str,
    items_step1: List[Dict],
    generated_at_override: str | None = None,
    logger: Optional[EventLogger] = None,
) -> Tuple[Path, Path]:
    """
    Write Step 2 output in dry-run mode with placeholders.
    
    Args:
        out_dir: Output directory
        run_id: Run identifier
        paramhash6: Parameter hash (6 chars)
        schema_version: Schema version
        input_file: Input file path
        items_step1: Step 1 items to process
        
    Returns:
        Tuple of (JSONL path, meta.json path)
    """
    # Ensure output directory exists
    out_dir.mkdir(parents=True, exist_ok=True)
    ensure_empty_placeholder()
    generated_at = generated_at_override or now_utc_iso()
    
    if logger:
        logger.log_event("step_start", 
                        message="Starting Step2 dry-run processing",
                        counts={"input_articles": len(items_step1)})
    
    ts2 = compact_ts(generated_at)
    jsonl_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.jsonl"
    meta_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.meta.json"

    with jsonl_path.open("w", encoding="utf-8") as f2:
        for it in items_step1:
            rec = {
                "id": it["id"],
                "title": it["title"],
                "url": it["url"],
                "publish_time": it["publish_time"],
                "source": it["source"],
                "relevance_score": it["relevance_score"],
                "urgency": it["urgency"],
                "confidence": it["confidence"],
                "project_name": it["project_name"],
                "content_path": get_empty_content_path(),
                "text_length": 0,
                "checksum_sha256": EMPTY_SHA256,
                "crawl_method": "dryrun",
                "crawl_success": False,
                "crawl_timestamp": generated_at,
                "extraction_metadata": {
                    "final_url": it["url"],
                    "status_code": 0,
                    "robots_allowed": False,
                },
            }
            f2.write(json.dumps(rec, ensure_ascii=False) + "\n")

    # Build dry-run compatible stats
    item_count = len(items_step1)
    meta = {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:content_crawl_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": {
                "crawl_strategy": "dryrun",
                "max_concurrent": int(os.getenv("CONCURRENT_REQUESTS", "3")),
                "respect_robots": os.getenv("RESPECT_ROBOTS_TXT", "true").lower() == "true",
            },
        },
        "processing_stats": {
            "total_processed": item_count,
            "successful_crawls": 0,
            "failed_crawls": item_count,
            "success_rate": 0.0,
            "processing_duration_seconds": 0.0,
            "articles_per_second": 0.0,
            "concurrent_workers": 1,
            "processing_mode": "sequential"
        },
        "idempotency_stats": {
            "reused_records": 0,
            "new_fetches": 0,
            "force_recrawl": False,
            "reuse_rate": 0.0
        },
        "cross_run_index_stats": {
            "total_entries": 0,
            "index_reused_count": 0,
            "index_reuse_rate": 0.0,
            "total_reuse_rate": 0.0
        },
        "deduplication_stats": {
            "total_input": item_count,
            "duplicates_removed": 0,
            "final_count": item_count,
            "canonical_url_dups": 0,
            "title_similarity_dups": 0,
            "deduplication_rate": 0.0,
            "enabled": False
        }
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonl_path, meta_path


def write_step2(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    input_file: str,
    items_step1: List[Dict],
    dry_run: bool = False,
    generated_at: str | None = None,
    logger: Optional[EventLogger] = None,
) -> Tuple[Path, Path]:
    """
    Write Step 2 output with actual crawling and extraction.
    
    Args:
        out_dir: Output directory
        run_id: Run identifier
        paramhash6: Parameter hash (6 chars)
        schema_version: Schema version
        input_file: Input file path
        items_step1: Step 1 items to process
        dry_run: If True, use dry-run placeholders instead of actual crawling
        
    Returns:
        Tuple of (JSONL path, meta.json path)
    """
    if dry_run:
        return write_step2_dryrun(
            out_dir, run_id, paramhash6, schema_version, input_file, items_step1, generated_at, logger
        )
    
    # Ensure output directory exists
    out_dir.mkdir(parents=True, exist_ok=True)

    if logger:
        logger.log_event("step_start", 
                        message="Starting Step2 processing",
                        counts={"input_articles": len(items_step1)})

    # Per-run deduplication
    enable_dedup = os.getenv("ENABLE_DEDUPLICATION", "1").lower() in {"1", "true", "yes"}
    deduplicated_items, dedup_stats = deduplicate_articles(items_step1, enable_dedup)
    
    if logger:
        logger.log_event("dedup_complete", 
                        message="Deduplication completed",
                        counts={
                            "before_dedup": dedup_stats.input_count,
                            "after_dedup": dedup_stats.output_count,
                            "duplicates_removed": dedup_stats.duplicates_removed
                        })
    
    # Use deduplicated items for processing
    items_to_process = deduplicated_items
    
    # Initialize cross-run index
    output_root = os.getenv("OUTPUT_ROOT", "data/output")
    cross_run_index = CrossRunIndex(output_root)
    cross_run_index.load_index()
    index_stats = cross_run_index.get_stats()

    # Real Step 2 processing
    generated_at = generated_at or now_utc_iso()
    ts2 = compact_ts(generated_at)
    jsonl_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.jsonl"
    meta_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.meta.json"
    
    # Configure concurrency
    max_concurrent = int(os.getenv("CONCURRENT_REQUESTS", "3"))
    enable_concurrent = max_concurrent > 1 and len(items_to_process) > 1
    
    # Configure force recrawl behavior
    force_recrawl = os.getenv("FORCE_RECRAWL", "0") == "1"
    
    # Initialize statistics tracker
    stats = Step2Stats(
        total_processed=len(items_to_process),
        force_recrawl=force_recrawl
    )
    processing_start = time.time()
    
    step2_records = []
    
    # Build existing records map for idempotency
    output_root_path = Path(os.getenv("OUTPUT_ROOT", "data/output"))
    existing_records = build_existing_records_map(
        output_root_path, paramhash6, schema_version, stats.force_recrawl
    )
    
    # Get crawl method and content root
    crawl_method = os.getenv("CRAWL_MODE", "stub")
    content_root = get_content_root()
    
    if enable_concurrent:
        logger.info(f"Processing {stats.total_processed} articles with {max_concurrent} concurrent workers")
        
        if logger:
            logger.log_event("batch_start", 
                            message=f"Starting concurrent processing",
                            counts={"batch_size": stats.total_processed, "max_workers": max_concurrent})
        
        start_time = time.time()
        
        # Concurrent processing
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            # Create fetcher and extractor instances for each worker
            future_to_item = {}
            
            for item in items_to_process:
                # Get reuse record and index entry
                existing_record, index_entry = get_reuse_record_and_index_entry(
                    item, existing_records, cross_run_index
                )
                
                # Record reuse statistics and track counts
                reuse_source = record_reuse_stats(existing_record, index_entry, cross_run_index)
                if reuse_source == "file_scan":
                    stats.reused_count += 1
                elif reuse_source == "cross_run_index":
                    stats.index_reused_count += 1
                else:
                    stats.new_fetches += 1
                
                if existing_record or index_entry:
                    # Skip fetcher/extractor creation for reused records
                    future = executor.submit(
                        process_single_article, 
                        item, None, None, generated_at, crawl_method, content_root,
                        existing_record, index_entry
                    )
                else:
                    # Each worker gets its own fetcher/extractor to avoid threading issues
                    fetcher = create_fetcher()
                    extractor = create_extractor()
                    future = executor.submit(
                        process_single_article, 
                        item, fetcher, extractor, generated_at, crawl_method, content_root,
                        None, None
                    )
                    
                future_to_item[future] = item
            
            # Collect results as they complete
            for future in as_completed(future_to_item):
                try:
                    step2_record = future.result()
                    step2_records.append(step2_record)
                    
                    if step2_record.crawl_success:
                        stats.successful_crawls += 1
                    else:
                        stats.failed_crawls += 1
                        
                except Exception as e:
                    item = future_to_item[future]
                    logger.error(f"Error processing article {item.get('id', 'unknown')}: {e}")
                    stats.failed_crawls += 1
    else:
        logger.info(f"Processing {stats.total_processed} articles sequentially")
        
        # Sequential processing (for small batches or when concurrency is disabled)
        fetcher = create_fetcher()
        extractor = create_extractor()
        
        for item in items_to_process:
            # Get reuse record and index entry
            existing_record, index_entry = get_reuse_record_and_index_entry(
                item, existing_records, cross_run_index
            )
            
            # Record reuse statistics and track counts
            reuse_source = record_reuse_stats(existing_record, index_entry, cross_run_index)
            if reuse_source == "file_scan":
                stats.reused_count += 1
            elif reuse_source == "cross_run_index":
                stats.index_reused_count += 1
            else:
                stats.new_fetches += 1
            
            step2_record = process_single_article(
                item, fetcher, extractor, generated_at, crawl_method, content_root,
                existing_record, index_entry
            )
            
            step2_records.append(step2_record)
            
            if step2_record.crawl_success:
                stats.successful_crawls += 1
            else:
                stats.failed_crawls += 1
    
    # Sort records by ID to maintain deterministic output order
    step2_records.sort(key=lambda r: r.id)
    
    # Add successful new fetches to cross-run index
    content_root_path = Path(get_content_root()).resolve()
    for record in step2_records:
        if (record.crawl_method not in ["reused", "dryrun"] and 
            record.crawl_success and 
            record.checksum_sha256 and 
            record.checksum_sha256 != EMPTY_SHA256):
            
            # Convert absolute content path to relative path with strict validation
            content_path = Path(record.content_path).resolve()
            try:
                content_relpath = str(content_path.relative_to(content_root_path))
                logger.debug(f"Content path converted to relative: {record.content_path} -> {content_relpath}")
            except ValueError:
                # Log warning and skip this entry for portability
                logger.warning(f"Content path not under CONTENT_ROOT ({content_root_path}), skipping index entry: {content_path}")
                logger.warning("This may indicate misconfigured CONTENT_ROOT or content storage outside expected directory")
                continue  # Skip adding to index instead of fallback
            
            cross_run_index.add_entry(
                url=record.url,
                checksum_sha256=record.checksum_sha256,
                content_relpath=content_relpath,
                run_id=run_id,
                crawl_method=record.crawl_method,
                fetched_at=record.crawl_timestamp,
                text_length=record.text_length,
                status="success" if record.crawl_success else "failed"
            )
    
    # Write JSONL output
    with jsonl_path.open("w", encoding="utf-8") as f2:
        for record in step2_records:
            f2.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")
    
    # Flush cross-run index delta
    index_flush_success = cross_run_index.flush_delta(out_dir)
    if not index_flush_success:
        logger.warning("Cross-run index flush failed - continuing anyway")
    
    # Finalize statistics
    stats.processing_duration = time.time() - processing_start
    
    # Build metadata using stats dataclass
    processing_stats = stats.to_processing_stats(max_concurrent, enable_concurrent)
    idempotency_stats = stats.to_idempotency_stats()
    cross_run_index_stats = stats.to_cross_run_index_stats(index_stats)
    
    meta = build_step2_metadata(
        schema_version, generated_at, run_id, input_file,
        processing_stats, idempotency_stats, cross_run_index_stats, dedup_stats
    )
    
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    
    # Log final processing statistics
    if logger:
        processing_duration_ms = int((time.time() - processing_start) * 1000)
        logger.log_event("batch_complete", 
                        message="Step2 batch processing completed",
                        counts={
                            "total_processed": stats.total_processed,
                            "successful_crawls": stats.successful_crawls,
                            "failed_crawls": stats.failed_crawls,
                            "reused_count": stats.reused_count,
                            "index_reused_count": stats.index_reused_count,
                            "new_fetches": stats.new_fetches
                        },
                        durations_ms={"batch_total": processing_duration_ms})
        
        logger.log_event("file_written", 
                        message="Step2 output files written",
                        counts={"records_written": len(step2_records)},
                        file={"output_path": str(jsonl_path), "meta_path": str(meta_path)})
    
    return jsonl_path, meta_path
