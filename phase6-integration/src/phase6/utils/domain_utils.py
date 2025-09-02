#!/usr/bin/env python3
"""
Domain utility functions for Phase 6.

Provides standardized domain extraction and normalization functions.
"""
import logging
from typing import Optional
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def extract_etld_plus1(url: str) -> Optional[str]:
    """
    Extract eTLD+1 domain from URL.
    
    This is a lightweight implementation. For higher fidelity, consider
    using tldextract library when available or implementing full PSL support.
    
    Args:
        url: URL to extract domain from
        
    Returns:
        eTLD+1 domain (e.g., "example.com") or None if invalid
    """
    if not url:
        return None
    
    try:
        # Ensure URL has scheme for proper parsing
        if not url.startswith(('http://', 'https://')):
            url = f'https://{url}'
            
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Remove www prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        
        # Simple eTLD+1 extraction (not perfect, but sufficient for stats)
        parts = domain.split('.')
        if len(parts) >= 2:
            return '.'.join(parts[-2:])  # Take last two parts
        return domain
        
    except Exception as e:
        logger.debug(f"Error extracting domain from {url}: {e}")
        return None