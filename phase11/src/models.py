"""
Phase 11 Data Models
資料結構定義，專注於核心需求：Profile 配置和 Markdown 輸出對比
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime
from src.constants import FILENAME_MAX_LENGTH


@dataclass
class Profile:
    """Site-specific extraction profile configuration."""
    version: int
    site: str
    match: List[str]
    selectors: Dict[str, Any]
    render: Dict[str, Any]
    
    @property
    def target_elements(self) -> List[str]:
        return self.selectors.get("target_elements", [])
    
    @property
    def excluded_selector(self) -> str:
        return self.selectors.get("excluded_selector", "")
    
    @property
    def excluded_tags(self) -> List[str]:
        return self.selectors.get("excluded_tags", [])
    
    @property
    def fallback_chain(self) -> List[str]:
        return self.selectors.get("fallback_chain", [])
    
    @property
    def wait_for(self) -> str:
        return self.render.get("wait_for", "")
    
    @property
    def timeout_ms(self) -> int:
        return self.render.get("timeout_ms", 5000)
    
    @property
    def js_enabled(self) -> bool:
        return self.render.get("js_enabled", False)
    
    @property
    def scroll(self) -> float:
        return self.render.get("scroll", 0.0)


@dataclass
class Variant:
    """Quality thresholds and scoring weights configuration."""
    name: str
    thresholds: Dict[str, float]
    weights: Dict[str, float]
    overrides: Dict[str, Any] = field(default_factory=dict)
    
    def get_threshold(self, site: str, threshold_type: str) -> float:
        """Get threshold value with site-specific overrides."""
        if site in self.overrides:
            site_overrides = self.overrides[site]
            if "thresholds" in site_overrides and threshold_type in site_overrides["thresholds"]:
                return site_overrides["thresholds"][threshold_type]
        return self.thresholds.get(threshold_type, 0.6)


@dataclass
class URLRecord:
    """URL 記錄，從 Phase 8 DB 載入"""
    id: int                          # 文章的唯一 ID，也用於檔案命名
    title: str                       # 文章的標題
    url: str                         # 要爬取的目標 URL
    published: Optional[datetime]    # 文章的發布時間
    result: str                      # AI 分類結果：relevant、irrelevant、uncertain 或 error
    confidence: str                  # AI 分類置信度：high、medium、low 或 unknown
    
    @property
    def domain(self) -> str:
        """Extract domain from URL."""
        try:
            from urllib.parse import urlparse
            return urlparse(self.url).netloc.lower()
        except Exception:
            return ""


@dataclass
class ContentFeatures:
    """Extracted content features for quality assessment."""
    length: int = 0
    paragraphs: int = 0
    link_density: float = 0.0
    structure_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "len": self.length,
            "paragraphs": self.paragraphs,
            "link_density": self.link_density,
            "structure": self.structure_score
        }


@dataclass
class ExtractionTimings:
    """Timing information for extraction process."""
    total: int = 0
    crawl: int = 0
    extract: int = 0
    
    def to_dict(self) -> Dict[str, int]:
        return {
            "total": self.total,
            "crawl": self.crawl,
            "extract": self.extract
        }


@dataclass
class ExtractionResult:
    """Complete extraction result with metadata."""
    url: str
    profile: str
    variant: str
    success: bool
    content: str = ""
    title: Optional[str] = None
    strategy_path: List[str] = field(default_factory=list)
    features: ContentFeatures = field(default_factory=ContentFeatures)
    timings_ms: ExtractionTimings = field(default_factory=ExtractionTimings)
    error_message: Optional[str] = None
    created_at: Optional[str] = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "url": self.url,
            "title": self.title,
            "profile": self.profile,
            "variant": self.variant,
            "strategy_path": self.strategy_path,
            "features": self.features.to_dict(),
            "success": self.success,
            "timings_ms": self.timings_ms.to_dict(),
            "error_message": self.error_message,
            "created_at": self.created_at
        }
    
    def get_filename(self, url_record: URLRecord) -> str:
        """Generate filename for markdown output."""
        clean_title = "untitled"
        if self.title:
            clean_title = "".join(c for c in self.title if c.isalnum() or c in "-_").strip()
            clean_title = clean_title[:FILENAME_MAX_LENGTH]
        elif url_record.title:
            clean_title = "".join(c for c in url_record.title if c.isalnum() or c in "-_").strip()
            clean_title = clean_title[:FILENAME_MAX_LENGTH]
        
        return f"{url_record.id}_{self.profile}_{self.variant}_{clean_title}.md"
    
    def get_terminal_summary(self) -> str:
        """Generate terminal summary line."""
        status = "✓" if self.success else "✗"
        domain = URLRecord(0, "", self.url, None, "", "").domain
        
        if self.success:
            features = f"{self.features.length}字 {self.features.paragraphs}段"
            timing = f"{self.timings_ms.total/1000:.1f}s"
            strategy = "→".join(self.strategy_path) if self.strategy_path else "unknown"
            return f"{status} {self.profile}/{self.variant} | {domain} | {features} | {timing} | {strategy}"
        else:
            timing = f"{self.timings_ms.total/1000:.1f}s"
            error = self.error_message or "unknown error"
            return f"{status} {self.profile}/{self.variant} | {domain} | 失敗: {error} | {timing}"
    
    def get_markdown_header(self, url_record: URLRecord, include_metadata: bool = True) -> str:
        """
        Generate markdown header with metadata from database record.
        
        Args:
            url_record: Original URL record from Phase 8 database
            include_metadata: Whether to include metadata header (configurable)
            
        Returns:
            Formatted metadata header as HTML comments
        """
        if not include_metadata:
            return ""
        
        header_lines = [
            f"<!-- URL: {url_record.url} -->",
            f"<!-- Title: {url_record.title} -->",
        ]
        
        # Add published date if available
        if url_record.published:
            header_lines.append(f"<!-- Published: {url_record.published.isoformat()} -->")
        
        # Add Phase 8 AI classification results
        header_lines.extend([
            f"<!-- Result: {url_record.result} -->",
            f"<!-- Confidence: {url_record.confidence} -->",
        ])
        
        # Add extraction metadata
        header_lines.extend([
            f"<!-- Profile: {self.profile} -->",
            f"<!-- Variant: {self.variant} -->",
            f"<!-- Extracted: {self.created_at} -->",
            f"<!-- Success: {self.success} -->",
        ])
        
        # Add content statistics
        if self.success:
            header_lines.extend([
                f"<!-- Content Length: {self.features.length} chars -->",
                f"<!-- Paragraphs: {self.features.paragraphs} -->",
                f"<!-- Link Density: {self.features.link_density:.3f} -->",
                f"<!-- Processing Time: {self.timings_ms.total}ms -->",
            ])
            
            if self.strategy_path:
                header_lines.append(f"<!-- Strategy Path: {' → '.join(self.strategy_path)} -->")
        
        if self.error_message:
            header_lines.append(f"<!-- Error: {self.error_message} -->")
        
        # Add separator and return
        header_lines.append("")  # Empty line after metadata
        
        return "\n".join(header_lines)
    
    def get_full_markdown_content(self, url_record: URLRecord, include_metadata: bool = True) -> str:
        """
        Get complete markdown content with optional metadata header.
        
        Args:
            url_record: Original URL record from Phase 8 database  
            include_metadata: Whether to include metadata header
            
        Returns:
            Complete markdown content with optional metadata header
        """
        header = self.get_markdown_header(url_record, include_metadata)
        
        if header:
            return f"{header}\n{self.content}"
        else:
            return self.content
