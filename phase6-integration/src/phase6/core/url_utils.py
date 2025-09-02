"""
URL normalization and canonicalization utilities for deduplication.

Provides utilities to normalize URLs for consistent comparison and deduplication,
including handling of UTM parameters, scheme normalization, and path cleanup.
"""

import re
from typing import Set
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode


# Common tracking parameters to remove for canonicalization
TRACKING_PARAMS = frozenset([
    # UTM parameters
    'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
    # Facebook
    'fbclid', 'fb_source', 'fb_ref', 
    # Google Analytics
    'gclid', 'gclsrc', 'dclid',
    # Other tracking
    'ref', 'referrer', 'source', 'campaign', 'affiliate', 'partner',
    'clickid', 'msclkid', 'igshid', '_hsenc', '_hsmi',
    # Newsletter/email tracking
    'mc_cid', 'mc_eid', 'mkt_tok',
    # Social media
    'share', 'shared', 's', 'ss', 'ss_source',
    # Time-based parameters (often dynamic)
    't', 'time', 'timestamp', '_t',
    # Session parameters
    'sessionid', 'session', 'sid'
])

# Additional parameters that are often not content-related
DYNAMIC_PARAMS = frozenset([
    'v', 'ver', 'version', 'rev', 'r',
    'cache', 'cb', 'cachebuster', 'nocache',
    'rand', 'random', 'rnd',
    'debug', 'test', 'dev'
])


def normalize_title(title: str) -> str:
    """
    Normalize article title for cross-source duplicate detection.
    
    Args:
        title: Original article title
        
    Returns:
        Normalized title for comparison
    """
    if not title:
        return ""
    
    # Convert to lowercase for case-insensitive comparison
    normalized = title.lower().strip()
    
    # Remove common prefixes and suffixes that vary between sources
    prefixes_to_remove = [
        'breaking:', 'urgent:', 'exclusive:', 'news:', 'report:',
        'update:', 'alert:', 'analysis:', 'opinion:', 'editorial:'
    ]
    
    for prefix in prefixes_to_remove:
        if normalized.startswith(prefix):
            normalized = normalized[len(prefix):].strip()
            break
    
    # Remove common suffixes
    suffixes_to_remove = [
        '| reuters', '| bloomberg', '| cnn', '| bbc', '| ap news',
        '- reuters', '- bloomberg', '- cnn', '- bbc', '- ap news',
        '(update)', '(updated)', '(breaking)', '(exclusive)'
    ]
    
    for suffix in suffixes_to_remove:
        if normalized.endswith(suffix):
            normalized = normalized[:-len(suffix)].strip()
            break
    
    # Normalize whitespace
    normalized = re.sub(r'\s+', ' ', normalized)
    
    # Remove punctuation at start/end that might vary
    normalized = normalized.strip('.,!?:;-')
    
    return normalized


def canonicalize_url(url: str, 
                     remove_tracking: bool = True,
                     remove_dynamic: bool = True,
                     prefer_https: bool = True,
                     remove_fragment: bool = True,
                     normalize_path: bool = True) -> str:
    """
    Canonicalize URL for consistent comparison and deduplication.
    
    Args:
        url: Original URL
        remove_tracking: Remove known tracking parameters
        remove_dynamic: Remove dynamic parameters like cache busters  
        prefer_https: Convert HTTP to HTTPS where possible
        remove_fragment: Remove URL fragment (#section)
        normalize_path: Normalize path (remove trailing slash, etc.)
        
    Returns:
        Canonicalized URL string
    """
    if not url:
        return ""
    
    try:
        parsed = urlparse(url.strip())
        
        # Normalize scheme
        scheme = parsed.scheme.lower()
        if prefer_https and scheme == 'http':
            scheme = 'https'
        
        # Normalize hostname (lowercase)
        netloc = parsed.netloc.lower()
        
        # Remove www. prefix for consistency (controversial choice - could be configurable)
        if netloc.startswith('www.') and netloc.count('.') >= 2:
            netloc = netloc[4:]
        
        # Normalize path
        path = parsed.path
        if normalize_path:
            # Remove trailing slash unless it's the root path
            if len(path) > 1 and path.endswith('/'):
                path = path[:-1]
            # Normalize multiple slashes
            path = re.sub(r'/+', '/', path)
        
        # Process query parameters
        query = ""
        if parsed.query:
            params = parse_qs(parsed.query, keep_blank_values=True)
            
            # Remove tracking parameters
            if remove_tracking:
                params = {k: v for k, v in params.items() 
                         if k.lower() not in TRACKING_PARAMS}
            
            # Remove dynamic parameters
            if remove_dynamic:
                params = {k: v for k, v in params.items() 
                         if k.lower() not in DYNAMIC_PARAMS}
            
            # Sort parameters for consistent ordering
            if params:
                # Flatten single-item lists for cleaner URLs
                clean_params = {}
                for k, v in params.items():
                    if len(v) == 1:
                        clean_params[k] = v[0]
                    else:
                        clean_params[k] = v
                
                query = urlencode(sorted(clean_params.items()), doseq=True)
        
        # Remove fragment if requested
        fragment = "" if remove_fragment else parsed.fragment
        
        # Reconstruct URL
        canonical = urlunparse((scheme, netloc, path, parsed.params, query, fragment))
        
        return canonical
        
    except Exception as e:
        # If canonicalization fails, return original URL
        # This ensures we don't lose URLs due to parsing errors
        return url


def extract_domain_key(url: str) -> str:
    """
    Extract domain key for grouping related URLs.
    
    Args:
        url: URL to extract domain from
        
    Returns:
        Domain key (eTLD+1 approximation)
    """
    try:
        parsed = urlparse(url)
        netloc = parsed.netloc.lower()
        
        # Remove www prefix
        if netloc.startswith('www.'):
            netloc = netloc[4:]
        
        # Simple eTLD+1 extraction
        parts = netloc.split('.')
        if len(parts) >= 2:
            return f"{parts[-2]}.{parts[-1]}"
        return netloc
        
    except Exception:
        return "unknown"


def urls_likely_duplicate(url1: str, url2: str, 
                         strict: bool = False) -> bool:
    """
    Check if two URLs are likely duplicates using heuristics.
    
    Args:
        url1, url2: URLs to compare
        strict: Use strict comparison (canonicalized URLs must match exactly)
               vs loose comparison (allow minor path differences)
        
    Returns:
        True if URLs are likely duplicates
    """
    if not url1 or not url2:
        return False
    
    # Exact match
    if url1 == url2:
        return True
    
    # Canonicalized match
    canon1 = canonicalize_url(url1)
    canon2 = canonicalize_url(url2)
    
    if canon1 == canon2:
        return True
    
    if strict:
        return False
    
    # Loose comparison - same domain and similar path
    try:
        parsed1 = urlparse(canon1)
        parsed2 = urlparse(canon2)
        
        # Must be same domain
        if parsed1.netloc != parsed2.netloc:
            return False
        
        # Check if paths are similar (e.g., trailing slash differences)
        path1 = parsed1.path.strip('/')
        path2 = parsed2.path.strip('/')
        
        if path1 == path2:
            return True
        
        # Check for common variations (e.g., index.html)
        if path1 in [path2 + '/index.html', path2 + '/index.php', path2 + '/']:
            return True
        if path2 in [path1 + '/index.html', path1 + '/index.php', path1 + '/']:
            return True
        
        return False
        
    except Exception:
        return False


def generate_url_variants(url: str) -> Set[str]:
    """
    Generate common URL variants for broader duplicate detection.
    
    Args:
        url: Base URL
        
    Returns:
        Set of URL variants to check against
    """
    variants = {url}
    
    try:
        # Add canonicalized version
        canonical = canonicalize_url(url)
        variants.add(canonical)
        
        parsed = urlparse(canonical)
        
        # Add scheme variants
        if parsed.scheme == 'https':
            http_variant = canonical.replace('https://', 'http://', 1)
            variants.add(http_variant)
        elif parsed.scheme == 'http':
            https_variant = canonical.replace('http://', 'https://', 1)
            variants.add(https_variant)
        
        # Add www variants
        if parsed.netloc.startswith('www.'):
            no_www = canonical.replace('://www.', '://', 1)
            variants.add(no_www)
        else:
            with_www = canonical.replace('://', '://www.', 1)
            variants.add(with_www)
        
        # Add trailing slash variants
        if not parsed.path.endswith('/') and parsed.path != '':
            with_slash = canonical + '/'
            variants.add(with_slash)
        elif parsed.path.endswith('/') and len(parsed.path) > 1:
            without_slash = canonical[:-1]
            variants.add(without_slash)
        
    except Exception:
        pass
    
    return variants


# Export main functions
__all__ = [
    'canonicalize_url',
    'normalize_title', 
    'extract_domain_key',
    'urls_likely_duplicate',
    'generate_url_variants',
    'TRACKING_PARAMS',
    'DYNAMIC_PARAMS'
]