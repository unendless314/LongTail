"""
Data contracts and interfaces for Phase 6 Step 2 processing.

Defines stable interfaces to prevent test churn and ensure contract compliance.
"""
from dataclasses import dataclass
from typing import Optional, Dict, Any
from enum import Enum


class CrawlMode(Enum):
    """Crawling strategy mode."""
    STUB = "stub"
    LIVE = "live" 
    CRAWL4AI = "crawl4ai"


class FetchStatus(Enum):
    """HTTP fetch result status."""
    SUCCESS = "success"
    TIMEOUT = "timeout"
    FORBIDDEN = "forbidden"
    NOT_FOUND = "not_found"
    TOO_LARGE = "too_large"
    INVALID_CONTENT_TYPE = "invalid_content_type"
    ROBOTS_BLOCKED = "robots_blocked"
    NETWORK_ERROR = "network_error"
    UNKNOWN_ERROR = "unknown_error"


@dataclass
class FetchResult:
    """Result of HTTP content fetching."""
    success: bool
    url: str
    final_url: str
    status_code: int
    content_type: Optional[str] = None
    content_bytes: Optional[bytes] = None
    error_message: Optional[str] = None
    fetch_status: Optional[FetchStatus] = None
    robots_allowed: bool = True
    duration_ms: int = 0
    bytes_downloaded: int = 0


@dataclass  
class ExtractResult:
    """Result of text extraction from HTML content."""
    success: bool
    raw_text: str
    clean_text: str
    text_length: int
    checksum_sha256: str
    content_path: str
    error_message: Optional[str] = None
    extraction_metadata: Optional[Dict[str, Any]] = None


@dataclass
class Step2Record:
    """Complete Step 2 JSONL record structure."""
    # Fields from Step 1 (preserved)
    id: int
    title: str
    url: str
    publish_time: str
    source: str
    relevance_score: float
    urgency: str
    confidence: str
    project_name: Optional[str]
    
    # Step 2 specific fields
    content_path: str
    text_length: int
    checksum_sha256: str
    crawl_method: str
    crawl_success: bool
    crawl_timestamp: str
    
    # Extraction metadata
    extraction_metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSONL serialization."""
        return {
            "id": self.id,
            "title": self.title, 
            "url": self.url,
            "publish_time": self.publish_time,
            "source": self.source,
            "relevance_score": self.relevance_score,
            "urgency": self.urgency,
            "confidence": self.confidence,
            "project_name": self.project_name,
            "content_path": self.content_path,
            "text_length": self.text_length,
            "checksum_sha256": self.checksum_sha256,
            "crawl_method": self.crawl_method,
            "crawl_success": self.crawl_success,
            "crawl_timestamp": self.crawl_timestamp,
            "extraction_metadata": self.extraction_metadata
        }


# Constants for Step 2 processing
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
DEFAULT_USER_AGENT = "Mozilla/5.0 (compatible; Phase6Crawler/1.0)"
ALLOWED_CONTENT_TYPES = frozenset([
    "text/html", 
    "application/xhtml+xml",
    "text/plain"
])