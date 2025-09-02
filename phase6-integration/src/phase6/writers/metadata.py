"""
Metadata building utilities for Phase 6 Step 2 processing.

Centralizes Step 2 metadata dictionary construction to prevent drift.
"""
import os
from dataclasses import dataclass
from typing import Dict, Any


@dataclass
class Step2Stats:
    """Encapsulates Step 2 processing statistics and counters."""
    total_processed: int = 0
    successful_crawls: int = 0
    failed_crawls: int = 0
    reused_count: int = 0
    new_fetches: int = 0
    index_reused_count: int = 0
    processing_duration: float = 0.0
    force_recrawl: bool = False
    
    def to_processing_stats(self, max_concurrent: int, enable_concurrent: bool) -> Dict[str, Any]:
        """Convert to processing statistics dictionary."""
        return {
            "total_processed": self.total_processed,
            "successful_crawls": self.successful_crawls,
            "failed_crawls": self.failed_crawls,
            "success_rate": self.successful_crawls / self.total_processed if self.total_processed > 0 else 0.0,
            "processing_duration_seconds": round(self.processing_duration, 2),
            "articles_per_second": round(self.total_processed / self.processing_duration, 2) if self.processing_duration > 0 else 0.0,
            "concurrent_workers": max_concurrent if enable_concurrent else 1,
            "processing_mode": "concurrent" if enable_concurrent else "sequential"
        }
    
    def to_idempotency_stats(self) -> Dict[str, Any]:
        """Convert to idempotency statistics dictionary."""
        return {
            "reused_records": self.reused_count,
            "new_fetches": self.new_fetches,
            "force_recrawl": self.force_recrawl,
            "reuse_rate": self.reused_count / self.total_processed if self.total_processed > 0 else 0.0
        }
    
    def to_cross_run_index_stats(self, index_stats: Dict[str, Any]) -> Dict[str, Any]:
        """Convert to cross-run index statistics dictionary."""
        return {
            **index_stats,
            "index_reused_count": self.index_reused_count,
            "index_reuse_rate": self.index_reused_count / self.total_processed if self.total_processed > 0 else 0.0,
            "total_reuse_rate": (self.reused_count + self.index_reused_count) / self.total_processed if self.total_processed > 0 else 0.0
        }


def build_step2_metadata(
    schema_version: str,
    generated_at: str,
    run_id: str,
    input_file: str,
    processing_stats: Dict[str, Any],
    idempotency_stats: Dict[str, Any],
    cross_run_index_stats: Dict[str, Any],
    dedup_stats: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Build complete Step 2 metadata dictionary.
    
    Args:
        schema_version: Schema version string
        generated_at: Generation timestamp
        run_id: Run identifier
        input_file: Input file path
        processing_stats: Processing statistics
        idempotency_stats: Idempotency statistics  
        cross_run_index_stats: Cross-run index statistics
        dedup_stats: Deduplication statistics
        
    Returns:
        Complete metadata dictionary for Step 2 meta.json
    """
    return {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:content_crawl_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": build_step2_params(),
        },
        "processing_stats": processing_stats,
        "idempotency_stats": idempotency_stats,
        "cross_run_index_stats": cross_run_index_stats,
        "deduplication_stats": dedup_stats
    }


def build_step2_params() -> Dict[str, Any]:
    """
    Build Step 2 parameters from environment variables.
    
    Returns:
        Parameters dictionary for Step 2 metadata
    """
    return {
        "crawl_strategy": os.getenv("CRAWL_MODE", "stub"),
        "max_concurrent": int(os.getenv("CONCURRENT_REQUESTS", "3")),
        "respect_robots": os.getenv("RESPECT_ROBOTS_TXT", "1").lower() in {"1", "true", "yes"},
        "crawl_timeout_s": int(os.getenv("CRAWL_TIMEOUT_S", "30")),
        "max_html_bytes": int(os.getenv("MAX_HTML_BYTES", "500000")),
        "user_agent": os.getenv("USER_AGENT", "Mozilla/5.0 (compatible; Phase6Crawler/1.0)"),
    }


def build_processing_stats(
    total_processed: int,
    successful_crawls: int,
    failed_crawls: int,
    processing_duration: float,
    max_concurrent: int,
    enable_concurrent: bool
) -> Dict[str, Any]:
    """
    Build processing statistics dictionary.
    
    Args:
        total_processed: Total articles processed
        successful_crawls: Number of successful crawls
        failed_crawls: Number of failed crawls
        processing_duration: Processing duration in seconds
        max_concurrent: Maximum concurrent workers
        enable_concurrent: Whether concurrent processing was enabled
        
    Returns:
        Processing statistics dictionary
    """
    return {
        "total_processed": total_processed,
        "successful_crawls": successful_crawls,
        "failed_crawls": failed_crawls,
        "success_rate": successful_crawls / total_processed if total_processed > 0 else 0.0,
        "processing_duration_seconds": round(processing_duration, 2),
        "articles_per_second": round(total_processed / processing_duration, 2) if processing_duration > 0 else 0.0,
        "concurrent_workers": max_concurrent if enable_concurrent else 1,
        "processing_mode": "concurrent" if enable_concurrent else "sequential"
    }


def build_idempotency_stats(
    reused_count: int,
    new_fetches: int,
    total_processed: int,
    force_recrawl: bool
) -> Dict[str, Any]:
    """
    Build idempotency statistics dictionary.
    
    Args:
        reused_count: Number of reused records
        new_fetches: Number of new fetches
        total_processed: Total articles processed
        force_recrawl: Whether force recrawl was enabled
        
    Returns:
        Idempotency statistics dictionary
    """
    return {
        "reused_records": reused_count,
        "new_fetches": new_fetches,
        "force_recrawl": force_recrawl,
        "reuse_rate": reused_count / total_processed if total_processed > 0 else 0.0
    }


def build_cross_run_index_stats(
    index_stats: Dict[str, Any],
    index_reused_count: int,
    reused_count: int,
    total_processed: int
) -> Dict[str, Any]:
    """
    Build cross-run index statistics dictionary.
    
    Args:
        index_stats: Base index statistics
        index_reused_count: Number of records reused from index
        reused_count: Number of records reused from file scan
        total_processed: Total articles processed
        
    Returns:
        Cross-run index statistics dictionary
    """
    return {
        **index_stats,
        "index_reused_count": index_reused_count,
        "index_reuse_rate": index_reused_count / total_processed if total_processed > 0 else 0.0,
        "total_reuse_rate": (reused_count + index_reused_count) / total_processed if total_processed > 0 else 0.0
    }