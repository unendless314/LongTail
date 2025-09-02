"""
Robots.txt compliance utilities for Phase 6 crawler.

Provides caching, allowlist override, and compliance checking functionality.
"""

import os
import logging
from typing import Optional, Set
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from pathlib import Path

from .contracts import DEFAULT_USER_AGENT

logger = logging.getLogger(__name__)

# Global robots cache to avoid repeated requests to same domain
_robots_cache: dict[str, RobotFileParser] = {}

# Global robots allowlist cache
_robots_allowlist: Optional[Set[str]] = None


def get_robots_parser(url: str) -> Optional[RobotFileParser]:
    """Get robots.txt parser for domain, cached."""
    try:
        parsed = urlparse(url)
        domain = f"{parsed.scheme}://{parsed.netloc}"
        
        if domain not in _robots_cache:
            rp = RobotFileParser()
            robots_url = urljoin(domain, "/robots.txt")
            rp.set_url(robots_url)
            try:
                rp.read()
                _robots_cache[domain] = rp
            except Exception as e:
                logger.debug(f"Failed to fetch robots.txt for {domain}: {e}")
                # Create permissive parser on failure: default to allow all
                rp = RobotFileParser()
                rp.set_url(robots_url)
                try:
                    # Mark as allow-all to avoid unintended blocking when offline
                    rp.allow_all = True
                except Exception:
                    pass
                _robots_cache[domain] = rp
        
        return _robots_cache[domain]
    except Exception as e:
        logger.debug(f"Error processing robots.txt for {url}: {e}")
        return None


def _load_robots_allowlist() -> Set[str]:
    """Load robots allowlist from file, cached."""
    global _robots_allowlist
    if _robots_allowlist is not None:
        return _robots_allowlist
    
    allowlist_path = os.getenv("ROBOTS_OVERRIDE_ALLOWLIST_PATH", "docs/crawler_allowlist.txt")
    _robots_allowlist = set()
    
    try:
        allowlist_file = Path(allowlist_path)
        if allowlist_file.exists():
            with allowlist_file.open('r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    # Skip comments and empty lines
                    if line and not line.startswith('#'):
                        # Remove inline comments
                        pattern = line.split('#')[0].strip()
                        if pattern:
                            _robots_allowlist.add(pattern)
            
            if _robots_allowlist:
                logger.info(f"Loaded {len(_robots_allowlist)} patterns from robots allowlist: {allowlist_path}")
        else:
            logger.debug(f"Robots allowlist file not found: {allowlist_path}")
    except Exception as e:
        logger.warning(f"Error loading robots allowlist from {allowlist_path}: {e}")
        _robots_allowlist = set()
    
    return _robots_allowlist


def _url_matches_allowlist(url: str, allowlist: Set[str]) -> bool:
    """Check if URL matches any pattern in the allowlist."""
    if not allowlist:
        return False
    
    try:
        parsed = urlparse(url)
        host = parsed.netloc.lower()
        path = parsed.path
        
        for pattern in allowlist:
            pattern = pattern.lower().strip()
            if not pattern:
                continue
                
            # Exact domain match
            if pattern == host:
                return True
                
            # Wildcard subdomain match (*.example.com)
            if pattern.startswith('*.'):
                base_domain = pattern[2:]
                if host == base_domain or host.endswith('.' + base_domain):
                    return True
            
            # Path pattern match (example.com/api/*)
            if '/' in pattern:
                pattern_host, pattern_path = pattern.split('/', 1)
                if host == pattern_host or (pattern_host.startswith('*.') and 
                                           (host == pattern_host[2:] or host.endswith('.' + pattern_host[2:]))):
                    # Check path pattern
                    if pattern_path.endswith('*'):
                        if path.startswith('/' + pattern_path[:-1]):
                            return True
                    elif path == '/' + pattern_path:
                        return True
        
        return False
    except Exception as e:
        logger.debug(f"Error matching URL {url} against allowlist: {e}")
        return False


def check_robots_allowed(url: str, user_agent: str = DEFAULT_USER_AGENT) -> bool:
    """Check if robots.txt allows fetching the URL."""
    respect_robots = os.getenv("RESPECT_ROBOTS_TXT", "1").lower() in {"1", "true", "yes"}
    if not respect_robots:
        return True
    
    # Check allowlist override
    override_enabled = os.getenv("ROBOTS_OVERRIDE_ENABLED", "false").lower() in {"1", "true", "yes"}
    if override_enabled:
        allowlist = _load_robots_allowlist()
        if _url_matches_allowlist(url, allowlist):
            logger.warning(f"ROBOTS OVERRIDE: Allowing access to {url} via allowlist (development/testing only)")
            return True
        
    try:
        rp = get_robots_parser(url)
        if rp is None:
            return True  # Default to allowed if can't check
        return rp.can_fetch(user_agent, url)
    except Exception as e:
        logger.debug(f"Error checking robots.txt for {url}: {e}")
        return True  # Default to allowed on error