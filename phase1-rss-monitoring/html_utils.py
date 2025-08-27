#!/usr/bin/env python3
"""
HTML utilities for cleaning and normalizing content.
"""

import re
from bs4 import BeautifulSoup
import logging

logger = logging.getLogger(__name__)


def clean_html_content(html_content: str) -> str:
    """Strip HTML tags and return plain text content.

    Returns the original content if parsing fails.
    """
    if not html_content:
        return html_content
    if "<" not in html_content:
        return html_content
    try:
        soup = BeautifulSoup(html_content, "html.parser")
        for script in soup(["script", "style"]):
            script.decompose()
        clean_text = soup.get_text(separator=" ", strip=True)
        clean_text = re.sub(r"\s+", " ", clean_text)
        return clean_text.strip()
    except Exception as e:
        logger.warning(f"HTML 清理失敗，使用原始內容: {e}")
        return html_content

