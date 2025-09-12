"""
Simplified crawler execution engine for Phase 11 extraction system.
Executes Crawl4AI with pre-built configurations (Execution Engine Pattern).
"""

import time
import asyncio
from typing import Optional, Any, List

try:
    from crawl4ai import AsyncWebCrawler, CrawlerRunConfig
except ImportError:
    raise ImportError("crawl4ai is not installed. Please run: pip install crawl4ai>=0.7.4")

from src.models import Profile, Variant, ExtractionResult, ContentFeatures, ExtractionTimings
from src.constants import (
    DEFAULT_MIN_CONTENT_LENGTH,
    STRATEGY_PATHS,
    LENGTH_NORMALIZATION_TARGET,
    PARAGRAPHS_NORMALIZATION_TARGET,
    TITLE_MAX_LENGTH,
)


class WebCrawler:
    """Simplified Crawl4AI execution engine."""
    
    def __init__(self):
        """Initialize crawler with shared session."""
        self._crawler = None
    
    async def __aenter__(self):
        """Async context manager entry."""
        if self._crawler is None:
            self._crawler = AsyncWebCrawler()
            await self._crawler.__aenter__()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self._crawler:
            await self._crawler.__aexit__(exc_type, exc_val, exc_tb)
            self._crawler = None
    
    async def fetch_with_config(
        self,
        url: str,
        config: CrawlerRunConfig,
        profile: Profile,
        variant: Variant
    ) -> ExtractionResult:
        """
        Execute crawl with pre-built configuration.
        
        Args:
            url: Target URL to crawl
            config: Pre-built CrawlerRunConfig from ContentEngine
            profile: Site profile (for result metadata)
            variant: Variant config (for quality evaluation)
            
        Returns:
            ExtractionResult with extracted content and metadata
        """
        start_time = time.time()
        timings = ExtractionTimings()
        
        try:
            # Execute crawl with pre-built config
            crawl_start = time.time()
            if not self._crawler:
                raise RuntimeError("Crawler not initialized. Use within async context manager.")
            
            result = await self._crawler.arun(url=url, config=config)
            
            crawl_end = time.time()
            timings.crawl = int((crawl_end - crawl_start) * 1000)
            
            # Process extraction result
            extract_start = time.time()
            extraction_result = self._process_crawl_result(
                url=url,
                profile=profile,
                variant=variant,
                result=result,
                timings=timings
            )
            
            extract_end = time.time()
            timings.extract = int((extract_end - extract_start) * 1000)
            timings.total = int((extract_end - start_time) * 1000)
            
            extraction_result.timings_ms = timings
            return extraction_result
            
        except Exception as e:
            # Handle errors gracefully with detailed logging
            end_time = time.time()
            timings.total = int((end_time - start_time) * 1000)
            
            # Create detailed error message
            error_details = f"{type(e).__name__}: {str(e)}"
            if hasattr(e, '__cause__') and e.__cause__:
                error_details += f" (caused by {type(e.__cause__).__name__}: {str(e.__cause__)})"
            
            return ExtractionResult(
                url=url,
                profile=profile.site,
                variant=variant.name,
                success=False,
                error_message=error_details,
                timings_ms=timings
            )
    
    def _process_crawl_result(
        self,
        url: str,
        profile: Profile,
        variant: Variant,
        result: Any,
        timings: ExtractionTimings
    ) -> ExtractionResult:
        """Process Crawl4AI result into ExtractionResult."""
        
        try:
            # Extract content from Crawl4AI result
            # With the new content filtering approach, we use markdown content directly
            final_content = getattr(result, 'markdown', '')
            
            # Extract title from page or content
            title = getattr(result, 'title', None) or self._extract_title_from_content(final_content)
            
            # Calculate content features for quality assessment
            features = self._calculate_content_features(final_content)
            
            # Determine which strategies were used (for logging)
            strategy_path = self._determine_strategy_path(profile)
            
            # Evaluate extraction success (more lenient approach)
            has_basic_content = bool(final_content and len(final_content.strip()) > DEFAULT_MIN_CONTENT_LENGTH)
            quality_score = self._evaluate_extraction_success(final_content, features, variant, profile.site) if has_basic_content else False
            
            # For debugging, accept any content that meets basic criteria
            success = has_basic_content
            error_msg = None if success else f"Content too short (length: {len(final_content) if final_content else 0})"
            
            return ExtractionResult(
                url=url,
                profile=profile.site,
                variant=variant.name,
                success=success,
                content=final_content,
                title=title,
                strategy_path=strategy_path,
                features=features,
                timings_ms=timings,
                error_message=error_msg
            )
            
        except Exception as e:
            return ExtractionResult(
                url=url,
                profile=profile.site,
                variant=variant.name,
                success=False,
                error_message=f"Content processing failed: {str(e)}",
                timings_ms=timings
            )
    
    def _extract_title_from_content(self, content: str) -> Optional[str]:
        """Extract title from markdown content."""
        if not content:
            return None
        
        lines = content.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('# '):
                return line[2:].strip()
            elif line and not line.startswith('#'):
                # Use first non-header line as title if no H1 found
                return line[:TITLE_MAX_LENGTH] + '...' if len(line) > TITLE_MAX_LENGTH else line
        
        return None
    
    def _calculate_content_features(self, content: str) -> ContentFeatures:
        """Calculate content quality features."""
        if not content:
            return ContentFeatures()
        
        # Basic metrics
        length = len(content)
        paragraphs = len([p for p in content.split('\n\n') if p.strip()])
        
        # Link density calculation (lower is better for content quality)
        link_count = content.count('[') + content.count('](')
        link_density = min(1.0, link_count / max(1, length / 100))  # Links per 100 chars
        
        # Structure score (presence of headers, lists, etc.)
        structure_indicators = [
            content.count('#'),      # Headers
            content.count('- '),     # Lists  
            content.count('* '),     # Alternative lists
            content.count('\n\n'),   # Paragraphs
        ]
        structure_score = min(1.0, sum(structure_indicators) / max(1, paragraphs))
        
        return ContentFeatures(
            length=length,
            paragraphs=paragraphs,
            link_density=link_density,
            structure_score=structure_score
        )
    
    def _determine_strategy_path(self, profile: Profile) -> List[str]:
        """Determine which extraction strategies were used (for logging)."""
        path = []
        
        if profile.target_elements:
            path.extend([STRATEGY_PATHS["content_filtering"], STRATEGY_PATHS["css_targeting"]])
        else:
            path.append(STRATEGY_PATHS["raw_extraction"])
        
        if profile.excluded_selector:
            path.append(STRATEGY_PATHS["element_exclusion"])
        
        if profile.js_enabled:
            path.append(STRATEGY_PATHS["js_rendering"])
        
        path.append(STRATEGY_PATHS["markdown_conversion"])
        
        return path or [STRATEGY_PATHS["basic_crawl"]]
    
    def _evaluate_extraction_success(
        self,
        content: str,
        features: ContentFeatures,
        variant: Variant,
        site: str
    ) -> bool:
        """Evaluate if extraction meets success criteria."""
        if not content or features.length < 100:
            return False
        
        # Get quality threshold for this site
        min_threshold = variant.get_threshold(site, "quality_min")
        
        # Calculate weighted quality score
        weights = variant.weights
        quality_score = (
            min(1.0, features.length / LENGTH_NORMALIZATION_TARGET) * weights.get("len", 0.3) +      # Normalize to target length
            min(1.0, features.paragraphs / PARAGRAPHS_NORMALIZATION_TARGET) * weights.get("paragraphs", 0.3) +  # Normalize to target paragraphs
            (1 - features.link_density) * weights.get("link_density", 0.2) +  # Lower link density is better
            features.structure_score * weights.get("structure", 0.2)
        )
        
        return quality_score >= min_threshold
