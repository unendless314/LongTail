"""
HTTP content fetcher entry point for Phase 6.

Provides a compatibility layer that exposes the historical symbols
under src.phase6.core.crawler and bridges robots functions so that
tests patching this module still affect underlying behavior.
"""

from .fetchers import create_fetcher
from .fetchers.stub import StubFetcher
from .fetchers.live import LiveFetcher
from . import robots as _robots_mod

# Save original robots functions for default behavior
_orig_get_robots_parser = _robots_mod.get_robots_parser

# Backward-compatible wrappers so tests can patch get_robots_parser here
def get_robots_parser(url: str):  # pragma: no cover - trivial wrapper
    # By default, delegate to the original robots implementation.
    # Tests may monkeypatch this function on src.phase6.core.crawler.
    return _orig_get_robots_parser(url)


def check_robots_allowed(url: str, user_agent: str = _robots_mod.DEFAULT_USER_AGENT):
    # Delegate to robots module after ensuring it references our wrapper
    # so that tests patching this symbol affect calls inside robots.check_robots_allowed
    _robots_mod.get_robots_parser = get_robots_parser
    return _robots_mod.check_robots_allowed(url, user_agent)


# Expose robots cache for tests
_robots_cache = _robots_mod._robots_cache

# Ensure robots module calls this function object, so tests patching here
# affect calls inside robots.check_robots_allowed
_robots_mod.get_robots_parser = get_robots_parser

# Re-export for backward compatibility
__all__ = [
    'create_fetcher',
    'StubFetcher', 
    'LiveFetcher',
    'check_robots_allowed',
    'get_robots_parser', 
    '_robots_cache'
]
