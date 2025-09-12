"""
Profile configuration loader for Phase 11 content extraction system.
Loads YAML-based site profiles and variants, provides domain matching.
"""

import os
import yaml
import logging
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse
from pathlib import Path

from src.models import Profile, Variant
from src.constants import (
    PROFILES_DIR,
    SITE_PROFILES_SUBDIR,
    VARIANTS_SUBDIR,
    YAML_EXTENSION,
)


class ProfileLoader:
    """Loads and manages site-specific extraction profiles and variants."""
    
    DEFAULT_VARIANT = "v1"
    
    def __init__(self, profiles_dir: str = PROFILES_DIR):
        """Initialize with profiles directory."""
        self._logger = logging.getLogger('phase11.profile_loader')
        self.profiles_dir = Path(profiles_dir)
        self.site_profiles_dir = self.profiles_dir / SITE_PROFILES_SUBDIR
        self.variants_dir = self.profiles_dir / VARIANTS_SUBDIR
        
        self._profiles_cache: Dict[str, Profile] = {}
        self._variants_cache: Dict[str, Variant] = {}
        
        # Load all profiles and variants on initialization
        self._load_all_profiles()
        self._load_all_variants()
    
    def _load_all_profiles(self) -> None:
        """Load all site profiles from YAML files."""
        if not self.site_profiles_dir.exists():
            raise FileNotFoundError(f"Site profiles directory not found: {self.site_profiles_dir}")
        
        for yaml_file in self.site_profiles_dir.glob(YAML_EXTENSION):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                
                profile = Profile(
                    version=config.get('version', 1),
                    site=config.get('site', yaml_file.stem),
                    match=config.get('match', []),
                    selectors=config.get('selectors', {}),
                    render=config.get('render', {})
                )
                
                self._profiles_cache[yaml_file.stem] = profile
                self._logger.info(f"Loaded profile: %s for domains: %s", yaml_file.stem, profile.match)
                
            except Exception as e:
                self._logger.warning("Failed to load profile %s: %s", yaml_file, e)
    
    def _load_all_variants(self) -> None:
        """Load all variants from YAML files."""
        if not self.variants_dir.exists():
            self._logger.warning("Variants directory not found: %s", self.variants_dir)
            # Create default variant
            self._variants_cache[self.DEFAULT_VARIANT] = Variant(
                name=self.DEFAULT_VARIANT,
                thresholds={"quality_min": 0.6, "quality_strict": 0.7},
                weights={"len": 0.3, "paragraphs": 0.3, "link_density": 0.2, "structure": 0.2}
            )
            return
        
        for yaml_file in self.variants_dir.glob(YAML_EXTENSION):
            try:
                with open(yaml_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                
                variant = Variant(
                    name=config.get('name', yaml_file.stem),
                    thresholds=config.get('thresholds', {}),
                    weights=config.get('weights', {}),
                    overrides=config.get('overrides', {})
                )
                
                self._variants_cache[yaml_file.stem] = variant
                self._logger.info("Loaded variant: %s", yaml_file.stem)
                
            except Exception as e:
                self._logger.warning("Failed to load variant %s: %s", yaml_file, e)
    
    def get_matching_profile(self, url: str) -> Profile:
        """Find the best matching profile for a given URL."""
        try:
            domain = urlparse(url).netloc.lower()
            
            # Try exact domain matches first
            for profile_name, profile in self._profiles_cache.items():
                for pattern in profile.match:
                    if self._domain_matches(domain, pattern):
                        return profile
            
            # Fallback to generic profile
            if 'generic' in self._profiles_cache:
                return self._profiles_cache['generic']
            
            # Last resort: create a minimal generic profile
            return self._create_fallback_profile()
            
        except Exception as e:
            self._logger.warning("Error matching profile for %s: %s", url, e)
            return self._create_fallback_profile()
    
    def _domain_matches(self, domain: str, pattern: str) -> bool:
        """Check if domain matches pattern (supports wildcards)."""
        if pattern == "*":
            return True
        if pattern.startswith("*."):
            # Subdomain wildcard: *.example.com
            suffix = pattern[2:]
            return domain == suffix or domain.endswith("." + suffix)
        return domain == pattern
    
    def _create_fallback_profile(self) -> Profile:
        """Create a basic fallback profile when no match is found."""
        return Profile(
            version=1,
            site="fallback",
            match=["*"],
            selectors={
                "target_elements": ["article", ".content", ".post", "main"],
                "excluded_selector": ".sidebar, .footer, .navigation, .ads",
                "excluded_tags": ["script", "style", "nav", "header", "footer", "aside"],
                "fallback_chain": ["specific_article", "content_areas", "main_element"]
            },
            render={
                "wait_for": 'js:() => document.querySelectorAll("p").length > 2',
                "timeout_ms": 5000,
                "js_enabled": False,
                "scroll": 0.0
            }
        )
    
    def get_variant(self, variant_name: Optional[str] = None) -> Variant:
        """Get variant by name, fallback to default if not found."""
        if variant_name is None:
            variant_name = self.DEFAULT_VARIANT
        
        if variant_name in self._variants_cache:
            return self._variants_cache[variant_name]
        
        print(f"Warning: Variant '{variant_name}' not found, using default")
        if self.DEFAULT_VARIANT in self._variants_cache:
            return self._variants_cache[self.DEFAULT_VARIANT]
        
        # Create minimal default variant
        return Variant(
            name=self.DEFAULT_VARIANT,
            thresholds={"quality_min": 0.6, "quality_strict": 0.7},
            weights={"len": 0.3, "paragraphs": 0.3, "link_density": 0.2, "structure": 0.2}
        )
    
    def list_profiles(self) -> List[str]:
        """Get list of available profile names."""
        return list(self._profiles_cache.keys())
    
    def list_variants(self) -> List[str]:
        """Get list of available variant names."""
        return list(self._variants_cache.keys())
    
    def get_profile_by_name(self, profile_name: str) -> Optional[Profile]:
        """Get profile by name, return None if not found."""
        return self._profiles_cache.get(profile_name)
    
    def get_auto_profile_summary(self, url: str) -> Tuple[str, str]:
        """Get auto-selected profile name and domain for logging."""
        profile = self.get_matching_profile(url)
        domain = urlparse(url).netloc.lower()
        return profile.site, domain
