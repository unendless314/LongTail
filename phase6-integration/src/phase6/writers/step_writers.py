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
from ..core.analyzer import ProjectAnalyzer
from ..core.url_utils import canonicalize_url, normalize_title, urls_likely_duplicate


EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
logger = logging.getLogger(__name__)


def process_single_article(item: Dict, fetcher, extractor, generated_at: str, existing_record: Dict = None) -> Step2Record:
    """Process a single article with crawling and extraction."""
    try:
        # Check if we can reuse existing record
        if existing_record:
            logger.debug(f"Reusing existing record for article {item['id']}")
            return Step2Record(
                # Step 1 fields (preserved from current item)
                id=item["id"],
                title=item["title"],
                url=item["url"],
                publish_time=item["publish_time"],
                source=item["source"],
                relevance_score=item["relevance_score"],
                urgency=item["urgency"],
                confidence=item["confidence"],
                project_name=item["project_name"],
                
                # Step 2 fields (reused from existing record)
                content_path=existing_record["content_path"],
                text_length=existing_record["text_length"],
                checksum_sha256=existing_record["checksum_sha256"],
                crawl_method="reused",
                crawl_success=True,
                crawl_timestamp=generated_at,
                
                # Extraction metadata (enhanced with idempotency info)
                extraction_metadata={
                    **existing_record.get("extraction_metadata", {}),
                    "idempotency": {
                        "reused_from_run_id": existing_record.get("run_id"),
                        "original_crawl_timestamp": existing_record.get("crawl_timestamp"),
                        "original_crawl_method": existing_record.get("crawl_method")
                    }
                }
            )
        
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
    # Ensure output directory exists
    out_dir.mkdir(parents=True, exist_ok=True)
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
    """
    Write Step 3 output with real project analysis if input is Step 2 JSONL.
    Keeps existing empty placeholder behavior for non-JSONL inputs to maintain test compatibility.
    """
    # Ensure output directory exists
    out_dir.mkdir(parents=True, exist_ok=True)
    generated_at = now_utc_iso()
    ts3 = compact_ts(generated_at)
    path = out_dir / f"projects_{ts3}_{paramhash6}_v{schema_version}.json"
    
    analysis_start = time.time()
    projects = []
    analyzer_stats = {
        "groups_formed": 0,
        "articles_grouped": 0,
        "merge_rules_hit": 0,
        "duration_seconds": 0.0
    }
    
    # Detect if input is Step 2 JSONL for real analysis
    if input_file and input_file.endswith('.jsonl'):
        logger.info(f"Detected Step 2 JSONL input: {input_file}, performing real analysis")
        
        try:
            # Load Step 2 records from JSONL
            step2_records = []
            input_path = Path(input_file)
            
            if input_path.exists():
                with input_path.open('r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if line:
                            data = json.loads(line)
                            # Convert dict to Step2Record
                            record = Step2Record(
                                id=data['id'],
                                title=data['title'],
                                url=data['url'],
                                publish_time=data['publish_time'],
                                source=data['source'],
                                relevance_score=data['relevance_score'],
                                urgency=data['urgency'],
                                confidence=data['confidence'],
                                project_name=data.get('project_name'),
                                content_path=data['content_path'],
                                text_length=data['text_length'],
                                checksum_sha256=data['checksum_sha256'],
                                crawl_method=data['crawl_method'],
                                crawl_success=data['crawl_success'],
                                crawl_timestamp=data['crawl_timestamp'],
                                extraction_metadata=data['extraction_metadata']
                            )
                            step2_records.append(record)
                
                if step2_records:
                    # Perform real analysis
                    analyzer = ProjectAnalyzer()
                    analysis_result = analyzer.analyze_projects(step2_records)
                    
                    # Convert projects to dict format
                    projects = [project.to_dict() for project in analysis_result.projects]
                    
                    # Update analyzer stats
                    analyzer_stats.update(analysis_result.to_metadata())
                    
                    logger.info(f"Analysis complete: {len(projects)} projects discovered from {len(step2_records)} articles")
                else:
                    logger.warning(f"No valid records found in {input_file}")
            else:
                logger.error(f"Input file does not exist: {input_file}")
                
        except Exception as e:
            logger.error(f"Error during Step 3 analysis: {e}")
            # Keep empty projects list on error
    else:
        logger.info("Non-JSONL input or no input file - using empty placeholder (maintains test compatibility)")
    
    analysis_duration = time.time() - analysis_start
    analyzer_stats["duration_seconds"] = round(analysis_duration, 2)
    
    # Build output document
    doc = {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:project_analysis_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": {
                "processing_mode": os.getenv("PROCESSING_MODE", "balanced"),
                "analysis_batch_size": int(os.getenv("ANALYSIS_BATCH_SIZE", "1")),
                "enable_batching": os.getenv("ENABLE_BATCHING", "false").lower() == "true",
                "min_confidence": float(os.getenv("MIN_CONFIDENCE", "0.3"))
            },
            "analyzer_stats": analyzer_stats
        },
        "projects": projects,
    }
    
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def deduplicate_articles(items: List[Dict], enable_dedup: bool = True) -> Tuple[List[Dict], Dict]:
    """
    Perform per-run deduplication of articles based on URL canonicalization and title normalization.
    
    Args:
        items: List of article items from Step 1
        enable_dedup: Whether to enable deduplication (can be disabled for testing)
        
    Returns:
        Tuple of (deduplicated_items, dedup_stats)
    """
    if not enable_dedup:
        return items, {
            "total_input": len(items),
            "duplicates_removed": 0,
            "final_count": len(items),
            "canonical_url_dups": 0,
            "title_similarity_dups": 0,
            "enabled": False
        }
    
    total_input = len(items)
    logger.info(f"Starting per-run deduplication on {total_input} articles")
    
    # Track statistics
    canonical_url_dups = 0
    title_similarity_dups = 0
    
    # Maps for deduplication
    canonical_url_to_item = {}  # canonical_url -> first item with that URL
    normalized_title_to_item = {}  # normalized_title -> first item with that title
    
    deduplicated_items = []
    seen_canonical_urls = set()
    seen_normalized_titles = set()
    
    for item in items:
        url = item.get("url", "")
        title = item.get("title", "")
        
        if not url or not title:
            # Keep items without URL or title as-is (shouldn't happen in normal data)
            deduplicated_items.append(item)
            continue
        
        # Canonicalize URL
        canonical_url = canonicalize_url(url)
        
        # Check for URL duplicates
        if canonical_url in seen_canonical_urls:
            canonical_url_dups += 1
            logger.debug(f"Skipping URL duplicate: {url} -> {canonical_url}")
            continue
        
        # Normalize title for comparison
        normalized_title = normalize_title(title)
        
        # Check for title similarity duplicates
        title_is_duplicate = False
        if normalized_title and len(normalized_title) > 10:  # Only check titles with meaningful length
            if normalized_title in seen_normalized_titles:
                title_similarity_dups += 1
                logger.debug(f"Skipping title duplicate: '{title}' -> '{normalized_title}'")
                title_is_duplicate = True
        
        if not title_is_duplicate:
            # This is a unique item - add it to results
            deduplicated_items.append(item)
            seen_canonical_urls.add(canonical_url)
            if normalized_title and len(normalized_title) > 10:
                seen_normalized_titles.add(normalized_title)
    
    # Prepare statistics
    final_count = len(deduplicated_items)
    duplicates_removed = total_input - final_count
    
    dedup_stats = {
        "total_input": total_input,
        "duplicates_removed": duplicates_removed,
        "final_count": final_count,
        "canonical_url_dups": canonical_url_dups,
        "title_similarity_dups": title_similarity_dups,
        "deduplication_rate": duplicates_removed / total_input if total_input > 0 else 0.0,
        "enabled": True
    }
    
    logger.info(f"Deduplication complete: {total_input} -> {final_count} articles "
               f"({duplicates_removed} duplicates removed, {dedup_stats['deduplication_rate']:.1%} rate)")
    logger.info(f"  URL canonicalization removed {canonical_url_dups} duplicates")
    logger.info(f"  Title normalization removed {title_similarity_dups} duplicates")
    
    return deduplicated_items, dedup_stats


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
    
    # Ensure output directory exists
    out_dir.mkdir(parents=True, exist_ok=True)

    # Per-run deduplication
    enable_dedup = os.getenv("ENABLE_DEDUPLICATION", "1").lower() in {"1", "true", "yes"}
    deduplicated_items, dedup_stats = deduplicate_articles(items_step1, enable_dedup)
    
    # Use deduplicated items for processing
    items_to_process = deduplicated_items

    # Real Step 2 processing
    generated_at = now_utc_iso()
    ts2 = compact_ts(generated_at)
    jsonl_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.jsonl"
    meta_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.meta.json"
    
    # Configure concurrency
    max_concurrent = int(os.getenv("CONCURRENT_REQUESTS", "3"))
    enable_concurrent = max_concurrent > 1 and len(items_to_process) > 1
    
    # Process statistics
    total_processed = len(items_to_process)
    successful_crawls = 0
    failed_crawls = 0
    processing_start = time.time()
    reused_count = 0
    new_fetches = 0
    
    step2_records = []
    
    # Idempotency check - try to reuse existing records
    force_recrawl = os.getenv("FORCE_RECRAWL", "0") == "1"
    
    if not force_recrawl:
        # Try to find existing Step 2 output with same paramhash6 and input_file
        existing_records = {}
        
        # Look for existing Step 2 files in the output directory tree  
        output_root = Path(os.getenv("OUTPUT_ROOT", "data/output"))
        if output_root.exists():
            for run_dir in output_root.iterdir():
                if not run_dir.is_dir():
                    continue
                for step2_file in run_dir.glob(f"step2_*_{paramhash6}_v{schema_version}.jsonl"):
                    try:
                        with step2_file.open('r', encoding='utf-8') as f:
                            for line in f:
                                line = line.strip()
                                if line:
                                    record_data = json.loads(line)
                                    record_id = record_data.get('id')
                                    url = record_data.get('url')
                                    checksum = record_data.get('checksum_sha256')
                                    content_path = record_data.get('content_path')
                                    
                                    # Check if content exists and has valid checksum
                                    if (record_id is not None and 
                                        checksum and checksum != EMPTY_SHA256 and 
                                        content_path and Path(content_path).exists()):
                                        # Use ID as primary key, URL as secondary
                                        existing_records[record_id] = record_data
                                        # Also index by URL if available
                                        if url and url not in existing_records:
                                            existing_records[url] = record_data
                    except Exception as e:
                        logger.debug(f"Error reading existing Step 2 file {step2_file}: {e}")
                        continue
        
        logger.info(f"Found {len(existing_records)} potentially reusable records from previous runs")
    else:
        existing_records = {}
        logger.info("FORCE_RECRAWL=1 - skipping idempotency checks")
    
    if enable_concurrent:
        logger.info(f"Processing {total_processed} articles with {max_concurrent} concurrent workers")
        
        # Concurrent processing
        with ThreadPoolExecutor(max_workers=max_concurrent) as executor:
            # Create fetcher and extractor instances for each worker
            future_to_item = {}
            
            for item in items_to_process:
                # Check for existing record
                existing_record = existing_records.get(item["id"]) or existing_records.get(item["url"])
                
                if existing_record:
                    # Skip fetcher/extractor creation for reused records
                    future = executor.submit(process_single_article, item, None, None, generated_at, existing_record)
                    reused_count += 1
                else:
                    # Each worker gets its own fetcher/extractor to avoid threading issues
                    fetcher = create_fetcher()
                    extractor = create_extractor()
                    future = executor.submit(process_single_article, item, fetcher, extractor, generated_at)
                    new_fetches += 1
                    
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
        
        for item in items_to_process:
            # Check for existing record
            existing_record = existing_records.get(item["id"]) or existing_records.get(item["url"])
            
            if existing_record:
                step2_record = process_single_article(item, None, None, generated_at, existing_record)
                reused_count += 1
            else:
                step2_record = process_single_article(item, fetcher, extractor, generated_at)
                new_fetches += 1
            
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
        },
        "idempotency_stats": {
            "reused_records": reused_count,
            "new_fetches": new_fetches,
            "force_recrawl": force_recrawl,
            "reuse_rate": reused_count / total_processed if total_processed > 0 else 0.0
        },
        "deduplication_stats": dedup_stats
    }
    
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonl_path, meta_path
