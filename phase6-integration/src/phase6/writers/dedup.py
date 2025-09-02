"""
Deduplication logic for Phase 6 Step 2 processing.

Handles per-run article deduplication based on URL canonicalization and title normalization.
"""
import logging
from typing import Dict, List, Tuple

from ..core.url_utils import canonicalize_url, normalize_title


logger = logging.getLogger(__name__)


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