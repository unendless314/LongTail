"""
Single article processing logic for Phase 6 Step 2.

Handles fetching, extraction, and record building for individual articles.
"""
import logging
from pathlib import Path
from typing import Dict, Optional

from ..core.contracts import Step2Record, EMPTY_SHA256


logger = logging.getLogger(__name__)


def process_single_article(
    item: Dict, 
    fetcher, 
    extractor, 
    generated_at: str, 
    crawl_method: str,
    content_root: str,
    existing_record: Optional[Dict] = None, 
    index_entry=None
) -> Step2Record:
    """
    Process a single article with crawling and extraction.
    
    Args:
        item: Step 1 article item
        fetcher: Fetcher instance (None for reused records)
        extractor: Extractor instance (None for reused records)
        generated_at: Timestamp for this processing run
        crawl_method: Crawl method string (e.g., "stub", "live")
        content_root: Content root path for relative path calculation
        existing_record: Existing record from file scan (optional)
        index_entry: Entry from cross-run index (optional)
        
    Returns:
        Step2Record instance
    """
    try:
        # Check if we can reuse existing record or index entry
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
                        "original_crawl_method": existing_record.get("crawl_method"),
                        "reuse_source": "file_scan"
                    }
                }
            )
        
        # Check if we can reuse from cross-run index
        elif index_entry:
            logger.debug(f"Reusing cross-run index entry for article {item['id']}")
            
            # Build content path from relative path
            content_root_path = Path(content_root)
            content_path = str(content_root_path / index_entry.content_relpath)
            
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
                
                # Step 2 fields (reused from index entry)
                content_path=content_path,
                text_length=index_entry.text_length or 0,
                checksum_sha256=index_entry.checksum_sha256,
                crawl_method="reused",
                crawl_success=True,
                crawl_timestamp=generated_at,
                
                # Extraction metadata (enhanced with idempotency info)
                extraction_metadata={
                    "final_url": index_entry.canonical_url,
                    "status_code": 200,
                    "robots_allowed": True,
                    "idempotency": {
                        "reused_from_run_id": index_entry.run_id,
                        "original_crawl_timestamp": index_entry.fetched_at,
                        "original_crawl_method": index_entry.crawl_method,
                        "reuse_source": "cross_run_index"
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
            crawl_method=crawl_method,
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
            crawl_method=crawl_method,
            crawl_success=False,
            crawl_timestamp=generated_at,
            extraction_metadata={
                "final_url": item["url"],
                "status_code": 0,
                "robots_allowed": False,
                "error_message": str(e)
            }
        )