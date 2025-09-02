"""
Reuse logic for Phase 6 Step 2 processing.

Handles existing record lookup from prior files and cross-run index integration.
"""
import json
import logging
from pathlib import Path
from typing import Dict, Tuple

from ..core.contracts import EMPTY_SHA256
from ..core.cross_run_index import CrossRunIndex


logger = logging.getLogger(__name__)


def build_existing_records_map(
    output_root: Path, 
    paramhash6: str, 
    schema_version: str, 
    force_recrawl: bool = False
) -> Dict[str, Dict]:
    """
    Build map of existing records from prior Step 2 files for idempotency.
    
    Args:
        output_root: Root output directory to scan
        paramhash6: Parameter hash to match
        schema_version: Schema version to match
        force_recrawl: If True, skip building the map
        
    Returns:
        Dict mapping record IDs and URLs to existing record data
    """
    if force_recrawl:
        logger.info("FORCE_RECRAWL=1 - skipping idempotency checks")
        return {}
    
    existing_records = {}
    
    # Look for existing Step 2 files in the output directory tree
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
    return existing_records


def get_reuse_record_and_index_entry(
    item: Dict, 
    existing_records: Dict[str, Dict], 
    cross_run_index: CrossRunIndex
) -> Tuple[Dict, object]:
    """
    Get reusable record from existing records or cross-run index.
    
    Args:
        item: Step 1 article item
        existing_records: Map of existing records from file scan
        cross_run_index: Cross-run index for lookup
        
    Returns:
        Tuple of (existing_record_or_None, index_entry_or_None)
    """
    # Check for existing record (file scan fallback)
    existing_record = existing_records.get(item["id"]) or existing_records.get(item["url"])
    
    # Check cross-run index if no existing record found
    index_entry = None
    if not existing_record:
        index_entry = cross_run_index.lookup_by_url(item["url"])
    
    return existing_record, index_entry


def record_reuse_stats(
    existing_record: Dict, 
    index_entry: object, 
    cross_run_index: CrossRunIndex
) -> str:
    """
    Record reuse statistics and return reuse source type.
    
    Args:
        existing_record: Existing record from file scan (or None)
        index_entry: Index entry from cross-run index (or None) 
        cross_run_index: Cross-run index for recording hits
        
    Returns:
        String indicating reuse source: "file_scan", "cross_run_index", or "new_fetch"
    """
    if existing_record:
        cross_run_index.record_file_scan_hit()
        return "file_scan"
    elif index_entry:
        # Cross-run index hits are recorded internally by lookup_by_url
        return "cross_run_index"
    else:
        cross_run_index.record_fetch()
        return "new_fetch"