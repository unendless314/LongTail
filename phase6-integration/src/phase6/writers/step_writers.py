from __future__ import annotations

import os
import gzip
import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Dict, List, Tuple

from ..utils.timezone import compact_ts, now_utc_iso
from ..core.contracts import Step2Record
from ..core.crawler import create_fetcher
from ..core.extract import create_extractor


EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
logger = logging.getLogger(__name__)


def process_single_article(item: Dict, fetcher, extractor, generated_at: str) -> Step2Record:
    """Process a single article with crawling and extraction."""
    try:
        # Fetch content
        fetch_result = fetcher.fetch(item["url"])
        
        if fetch_result.success and fetch_result.content_bytes:
            # Extract text from successful fetch
            extract_result = extractor.extract(
                fetch_result.content_bytes, 
                fetch_result.final_url
            )
        else:
            # Handle fetch failure - extract from empty content
            extract_result = extractor.extract(b"", item["url"])
        
        # Create Step 2 record
        step2_record = Step2Record(
            # Step 1 fields (preserved)
            id=item["id"],
            title=item["title"],
            url=item["url"],
            publish_time=item["publish_time"],
            source=item["source"],
            relevance_score=item["relevance_score"],
            urgency=item["urgency"],
            confidence=item["confidence"],
            project_name=item["project_name"],
            
            # Step 2 fields
            content_path=extract_result.content_path,
            text_length=extract_result.text_length,
            checksum_sha256=extract_result.checksum_sha256,
            crawl_method=os.getenv("CRAWL_MODE", "stub"),
            crawl_success=fetch_result.success,
            crawl_timestamp=generated_at,
            
            # Extraction metadata
            extraction_metadata={
                "final_url": fetch_result.final_url,
                "status_code": fetch_result.status_code,
                "robots_allowed": fetch_result.robots_allowed,
                "duration_ms": fetch_result.duration_ms,
                "bytes_downloaded": fetch_result.bytes_downloaded,
                **(extract_result.extraction_metadata or {}),
                **({"error_message": fetch_result.error_message} if fetch_result.error_message else {}),
                **({"fetch_status": fetch_result.fetch_status.value} if hasattr(fetch_result.fetch_status, 'value') else {})
            }
        )
        
        return step2_record
        
    except Exception as e:
        logger.error(f"Error processing article {item.get('id', 'unknown')}: {e}")
        # Return a failed record
        extract_result = extractor.extract(b"", item["url"])
        return Step2Record(
            id=item["id"],
            title=item["title"],
            url=item["url"],
            publish_time=item["publish_time"],
            source=item["source"],
            relevance_score=item["relevance_score"],
            urgency=item["urgency"],
            confidence=item["confidence"],
            project_name=item["project_name"],
            content_path=extract_result.content_path,
            text_length=0,
            checksum_sha256=EMPTY_SHA256,
            crawl_method=os.getenv("CRAWL_MODE", "stub"),
            crawl_success=False,
            crawl_timestamp=generated_at,
            extraction_metadata={
                "final_url": item["url"],
                "status_code": 0,
                "robots_allowed": False,
                "error_message": str(e)
            }
        )

def get_content_root() -> str:
    """Get configurable content root path."""
    return os.getenv("CONTENT_ROOT", "data/content")

def get_empty_content_path() -> str:
    """Get path for empty content placeholder."""
    # Import from extract module for consistency
    from ..core.extract import get_empty_content_path as extract_get_empty_path
    return extract_get_empty_path()


def ensure_empty_placeholder() -> None:
    empty_path = get_empty_content_path()
    p = Path(empty_path)
    if p.exists():
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(p, "wb") as gz:
        gz.write(b"")


def write_step1(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    generated_at: str,
    input_file: str,
    params: Dict,
    items: List[Dict],
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    ts1 = compact_ts(generated_at)
    path = out_dir / f"step1_{ts1}_{paramhash6}_v{schema_version}.json"
    doc = {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:title_filter_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": params,
        },
        "relevant_articles": items,
    }
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_step2_dryrun(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    input_file: str,
    items_step1: List[Dict],
) -> Tuple[Path, Path]:
    ensure_empty_placeholder()
    generated_at = now_utc_iso()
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
                "crawl_timestamp": now_utc_iso(),
                "extraction_metadata": {
                    "final_url": it["url"],
                    "status_code": 0,
                    "robots_allowed": False,
                },
            }
            f2.write(json.dumps(rec, ensure_ascii=False) + "\n")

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
        }
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonl_path, meta_path


def write_step3(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    input_file: str,
) -> Path:
    generated_at = now_utc_iso()
    ts3 = compact_ts(generated_at)
    path = out_dir / f"projects_{ts3}_{paramhash6}_v{schema_version}.json"
    doc = {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:project_analysis_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": {
                "processing_mode": os.getenv("PROCESSING_MODE", "balanced"),
                "analysis_batch_size": 1,
                "enable_batching": False,
            },
        },
        "projects": [],
    }
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_step2(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    input_file: str,
    items_step1: List[Dict],
    dry_run: bool = False,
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
            out_dir, run_id, paramhash6, schema_version, input_file, items_step1
        )
    
    # Real Step 2 processing
    generated_at = now_utc_iso()
    ts2 = compact_ts(generated_at)
    jsonl_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.jsonl"
    meta_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.meta.json"
    
    # Configure concurrency
    max_concurrent = int(os.getenv("CONCURRENT_REQUESTS", "3"))
    enable_concurrent = max_concurrent > 1 and len(items_step1) > 1
    
    # Process statistics
    total_processed = len(items_step1)
    successful_crawls = 0
    failed_crawls = 0
    processing_start = time.time()
    
    step2_records = []
    
    if enable_concurrent:
        logger.info(f"Processing {total_processed} articles with {max_concurrent} concurrent workers")
        
        # Concurrent processing
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            # Create fetcher and extractor instances for each worker
            future_to_item = {}
            
            for item in items_step1:
                # Each worker gets its own fetcher/extractor to avoid threading issues
                fetcher = create_fetcher()
                extractor = create_extractor()
                future = executor.submit(process_single_article, item, fetcher, extractor, generated_at)
                future_to_item[future] = item
            
            # Collect results as they complete
            for future in as_completed(future_to_item):
                try:
                    step2_record = future.result()
                    step2_records.append(step2_record)
                    
                    if step2_record.crawl_success:
                        successful_crawls += 1
                    else:
                        failed_crawls += 1
                        
                except Exception as e:
                    item = future_to_item[future]
                    logger.error(f"Error processing article {item.get('id', 'unknown')}: {e}")
                    failed_crawls += 1
    else:
        logger.info(f"Processing {total_processed} articles sequentially")
        
        # Sequential processing (for small batches or when concurrency is disabled)
        fetcher = create_fetcher()
        extractor = create_extractor()
        
        for item in items_step1:
            step2_record = process_single_article(item, fetcher, extractor, generated_at)
            step2_records.append(step2_record)
            
            if step2_record.crawl_success:
                successful_crawls += 1
            else:
                failed_crawls += 1
    
    # Sort records by ID to maintain deterministic output order
    step2_records.sort(key=lambda r: r.id)
    
    # Write JSONL output
    with jsonl_path.open("w", encoding="utf-8") as f2:
        for record in step2_records:
            f2.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")
    
    processing_duration = time.time() - processing_start
    
    # Write metadata file
    meta = {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:content_crawl_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": {
                "crawl_strategy": os.getenv("CRAWL_MODE", "stub"),
                "max_concurrent": int(os.getenv("CONCURRENT_REQUESTS", "3")),
                "respect_robots": os.getenv("RESPECT_ROBOTS_TXT", "1").lower() in {"1", "true", "yes"},
                "crawl_timeout_s": int(os.getenv("CRAWL_TIMEOUT_S", "30")),
                "max_html_bytes": int(os.getenv("MAX_HTML_BYTES", "500000")),
                "user_agent": os.getenv("USER_AGENT", "Mozilla/5.0 (compatible; Phase6Crawler/1.0)"),
            },
        },
        "processing_stats": {
            "total_processed": total_processed,
            "successful_crawls": successful_crawls,
            "failed_crawls": failed_crawls,
            "success_rate": successful_crawls / total_processed if total_processed > 0 else 0.0,
            "processing_duration_seconds": round(processing_duration, 2),
            "articles_per_second": round(total_processed / processing_duration, 2) if processing_duration > 0 else 0.0,
            "concurrent_workers": max_concurrent if enable_concurrent else 1,
            "processing_mode": "concurrent" if enable_concurrent else "sequential"
        }
    }
    
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonl_path, meta_path
