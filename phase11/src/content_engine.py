"""
Content configuration engine for Phase 11 extraction system.
Generates Crawl4AI configurations based on site profiles (Parameter Injection Pattern).
"""

from typing import Optional, List, Dict, Any

try:
    from crawl4ai import CrawlerRunConfig
except ImportError:
    raise ImportError("crawl4ai is not installed. Please run: pip install crawl4ai>=0.7.4")

from src.models import Profile, Variant
from src.constants import (
    DEFAULT_WORD_COUNT_THRESHOLD,
    DEFAULT_DELAY_BEFORE_RETURN_HTML,
    DEFAULT_PROCESS_IFRAMES,
    DEFAULT_REMOVE_OVERLAY_ELEMENTS,
    DEFAULT_PAGE_TIMEOUT_MS,
    MAX_DELAY_BEFORE_RETURN_HTML,
    RAW_EXCLUDED_TAGS,
    STRATEGY_PATHS
)


class ContentEngine:
    """Configuration injector that builds Crawl4AI configs from profiles."""
    
    def build_crawler_config(self, profile: Profile, variant: Variant) -> CrawlerRunConfig:
        """
        Build complete Crawl4AI configuration from profile and variant.
        
        Args:
            profile: Site-specific extraction profile
            variant: Quality thresholds and weights configuration
            
        Returns:
            Ready-to-use CrawlerRunConfig for Crawl4AI
        """
        config_params = {}
        
        # Base configuration optimized for content extraction
        config_params.update({
            'word_count_threshold': DEFAULT_WORD_COUNT_THRESHOLD,
            'remove_overlay_elements': DEFAULT_REMOVE_OVERLAY_ELEMENTS,
            'process_iframes': DEFAULT_PROCESS_IFRAMES,
            'delay_before_return_html': DEFAULT_DELAY_BEFORE_RETURN_HTML,
        })
        
        # Build content filtering configuration from profile
        content_config = self.build_content_filtering_config(profile)
        config_params.update(content_config)
        
        # Build JavaScript configuration
        js_config = self.build_js_config(profile)
        if js_config:
            config_params['js_code'] = js_config
        
        # Add wait conditions and timeouts
        wait_config = self.build_wait_conditions(profile)
        config_params.update(wait_config)
        
        return CrawlerRunConfig(**config_params)
    
    def build_content_filtering_config(self, profile: Profile) -> Dict[str, Any]:
        """
        Build content filtering configuration using CrawlerRunConfig built-in parameters.
        
        Args:
            profile: Site profile with target elements and selectors
            
        Returns:
            Dictionary of content filtering parameters for CrawlerRunConfig
        """
        config = {}
        
        # Use target elements for content selection (if specified)
        if profile.target_elements:
            config['target_elements'] = profile.target_elements
        
        # Use excluded selector for removing unwanted elements
        if profile.excluded_selector:
            config['excluded_selector'] = profile.excluded_selector
        
        # Use excluded tags for removing unwanted HTML tags
        if profile.excluded_tags:
            config['excluded_tags'] = profile.excluded_tags
        
        # For raw profile (no target elements), use minimal filtering
        if not profile.target_elements:
            # Only basic cleanup for raw extraction
            config['excluded_tags'] = RAW_EXCLUDED_TAGS
            config['remove_overlay_elements'] = DEFAULT_REMOVE_OVERLAY_ELEMENTS
        
        return config
    
    def build_js_config(self, profile: Profile) -> List[str]:
        """
        Build JavaScript configuration from profile render settings.
        
        Args:
            profile: Site profile with render configuration
            
        Returns:
            List of JavaScript code strings to execute
        """
        js_code = []
        
        # Only add JS if explicitly enabled
        if not profile.js_enabled:
            return js_code
        
        # Add wait condition JavaScript
        if profile.wait_for:
            js_code.append(profile.wait_for)
        
        # Add scrolling if configured
        if profile.scroll > 0:
            scroll_js = f"""
                // Scroll to trigger lazy loading
                window.scrollTo(0, document.body.scrollHeight * {profile.scroll});
                // Wait for content to load
                await new Promise(resolve => setTimeout(resolve, 1000));
            """
            js_code.append(scroll_js)
        
        # Add common content-loading patterns
        content_loading_js = """
            // Wait for common content indicators
            const waitForContent = async () => {
                let attempts = 0;
                while (attempts < 10) {
                    const articleCount = document.querySelectorAll('article, .post, .content').length;
                    const paragraphCount = document.querySelectorAll('p').length;
                    
                    if (articleCount > 0 && paragraphCount > 2) {
                        return true;
                    }
                    
                    await new Promise(resolve => setTimeout(resolve, 500));
                    attempts++;
                }
                return false;
            };
            
            await waitForContent();
        """
        js_code.append(content_loading_js)
        
        return js_code
    
    def build_wait_conditions(self, profile: Profile) -> Dict[str, Any]:
        """
        Build wait conditions and timeout settings from profile.
        
        Args:
            profile: Site profile with render configuration
            
        Returns:
            Dictionary of wait-related configuration parameters
        """
        config = {}
        
        # Set timeout based on profile or use reasonable default
        timeout_ms = profile.timeout_ms or DEFAULT_PAGE_TIMEOUT_MS
        config['page_timeout'] = timeout_ms
        config['delay_before_return_html'] = min(MAX_DELAY_BEFORE_RETURN_HTML, timeout_ms / 3000.0)
        
        return config
    
    
    def get_strategy_path(self, profile: Profile) -> List[str]:
        """
        Get strategy path that will be used for this profile (for logging).
        
        Args:
            profile: Site profile
            
        Returns:
            List of strategy names that will be applied
        """
        path = []
        
        if profile.target_elements:
            path.append(STRATEGY_PATHS["content_filtering"])
            path.append(STRATEGY_PATHS["css_targeting"])
        else:
            path.append(STRATEGY_PATHS["raw_extraction"])
        
        if profile.excluded_selector:
            path.append(STRATEGY_PATHS["element_exclusion"])
        
        if profile.js_enabled:
            path.append(STRATEGY_PATHS["js_rendering"])
        
        path.append(STRATEGY_PATHS["markdown_conversion"])
        
        return path or [STRATEGY_PATHS["basic_crawl"]]