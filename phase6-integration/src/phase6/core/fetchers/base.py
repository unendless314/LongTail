"""
Base fetcher interface for Phase 6 crawler system.
"""

from abc import ABC, abstractmethod
from ..contracts import FetchResult


class BaseFetcher(ABC):
    """Abstract base class for HTTP fetchers."""
    
    @abstractmethod
    def fetch(self, url: str) -> FetchResult:
        """Fetch content from URL and return result."""
        pass