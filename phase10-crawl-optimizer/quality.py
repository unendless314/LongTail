"""
Content quality scoring utilities for Phase 10.
Extracted from crawl_test.py to keep the CLI lean.
"""

from typing import Optional


def evaluate_content_quality(markdown: Optional[str]) -> float:
    """Return a heuristic quality score in [0, 1]."""
    if not markdown or len(markdown.strip()) < 100:
        return 0.0

    lines = markdown.split('\n')

    # Basic metrics
    total_chars = len(markdown)
    paragraph_count = len([line for line in lines if len(line.strip()) > 50])
    link_count = markdown.count('](')
    header_count = len([line for line in lines if line.startswith('#')])

    # Quality indicators
    avg_line_length = total_chars / max(len(lines), 1)
    link_density = link_count / max(total_chars / 100, 1)  # links per 100 chars
    content_ratio = paragraph_count / max(len(lines), 1)

    # Scoring
    score = 0.0

    # Length (0–0.3)
    if total_chars > 2000:
        score += 0.3
    elif total_chars > 1000:
        score += 0.2
    elif total_chars > 500:
        score += 0.1

    # Paragraphs (0–0.3)
    if paragraph_count > 5:
        score += 0.3
    elif paragraph_count > 2:
        score += 0.2
    elif paragraph_count > 0:
        score += 0.1

    # Link density (0–0.2)
    if link_density < 0.05:
        score += 0.2
    elif link_density < 0.1:
        score += 0.1

    # Structure (0–0.2)
    if header_count > 0 and content_ratio > 0.3:
        score += 0.2
    elif content_ratio > 0.2:
        score += 0.1

    return min(score, 1.0)

