"""
URL and selector strategies for Phase 10 crawling.
Splitting out from crawl_test.py for readability.
"""

from urllib.parse import urlparse, urlunparse
from typing import List, Tuple


def build_medium_amp_variants(original_url: str) -> List[str]:
    """Generate likely Medium AMP URL candidates in priority order."""
    try:
        p = urlparse(original_url)
        if "medium.com" not in p.netloc:
            return []

        path = p.path or "/"
        query = p.query or ""

        # Already AMP
        if path.rstrip('/').endswith('/amp'):
            return []

        candidates: List[str] = []

        # Generic: append /amp
        amp_path = path.rstrip('/') + '/amp'
        candidates.append(urlunparse(p._replace(path=amp_path, query=query)))
        candidates.append(urlunparse(p._replace(path=amp_path, query="")))

        # Explicit /p/<id>
        if '/p/' in path:
            p_amp = path.rstrip('/') + '/amp'
            candidates.insert(0, urlunparse(p._replace(path=p_amp, query="")))

        # Deduplicate and exclude original URL
        seen = {original_url}
        result: List[str] = []
        for u in candidates:
            if u not in seen:
                result.append(u)
                seen.add(u)
        return result
    except Exception:
        return []


def get_url_strategies(original_url: str) -> List[Tuple[str, str]]:
    """Return prioritized URL strategies as (name, url)."""
    strategies: List[Tuple[str, str]] = [("original", original_url)]

    # HackerNoon lite version
    if "hackernoon.com" in original_url:
        base_url = original_url.split('?')[0]
        lite_url = base_url.replace("hackernoon.com/", "hackernoon.com/lite/")
        strategies.insert(0, ("hackernoon_lite", lite_url))

    # Medium AMP variants
    elif "medium.com" in original_url:
        for amp in build_medium_amp_variants(original_url):
            strategies.insert(0, ("medium_amp", amp))

    # General: drop RSS param
    if "?source=rss" in original_url:
        clean_url = original_url.replace("?source=rss", "")
        strategies.insert(-1, ("no_rss", clean_url))

    # Deduplicate keeping order
    seen = set()
    deduped: List[Tuple[str, str]] = []
    for name, url in strategies:
        if url not in seen:
            deduped.append((name, url))
            seen.add(url)
    return deduped


def get_selector_priority_groups():
    """Selector priority from specific to generic."""
    return [
        ("specific_article", ['article']),
        ("content_classes", ['.post-content', '.entry-content', '.article-content']),
        ("news_content", ['.news-content', '.detail-content', '.story-content']),
        ("content_ids", ['#main-content', '#post-content', '#article-content']),
        ("cms_patterns", ['.post-body', '.entry-body', '.article-body']),
        ("content_areas", ['.content-area', '.single-content', '.page-content']),
        ("main_element", ['main']),
        ("generic_content", ['.content'])
    ]

