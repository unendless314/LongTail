#!/usr/bin/env python3
"""
Analysis utilities for RSS content.

This module centralizes keyword detection, negative keyword checks,
and project name extraction logic to reduce coupling with the main runner.

Notes:
- Uses config-driven strategies and patterns.
- Maintains lightweight module-level caches for compiled regex patterns.
"""

from __future__ import annotations

import re
from typing import List, Tuple, Optional, Dict, Any

import config

# Module-level caches for compiled regex patterns
_keyword_regex_cache = {}
_neg_kw_regex_cache = {}


def _pattern_for_keyword(kw: str) -> re.Pattern[str]:
    key = ("kw", kw)
    cached = _keyword_regex_cache.get(key)
    if cached is not None:
        return cached

    parts = [p for p in kw.strip().split() if p]
    if len(parts) == 1:
        base = re.escape(parts[0])
        if parts[0].isalpha():
            regex = rf"\b{base}(?:s|es|ed|ing)?\b"
        else:
            regex = rf"\b{base}\b"
    else:
        escaped = [rf"\b{re.escape(p)}\b" for p in parts]
        regex = r"\s+".join(escaped)

    compiled = re.compile(regex, re.IGNORECASE)
    _keyword_regex_cache[key] = compiled
    return compiled


def _pattern_for_neg_keyword(kw: str) -> re.Pattern[str]:
    key = ("neg", kw)
    cached = _neg_kw_regex_cache.get(key)
    if cached is not None:
        return cached

    parts = [p for p in kw.strip().split() if p]
    if len(parts) == 1:
        base = re.escape(parts[0])
        if parts[0].isalpha():
            regex = rf"\b{base}(?:s|es|ed|ing)?\b"
        else:
            regex = rf"\b{base}\b"
    else:
        escaped = [rf"\b{re.escape(p)}\b" for p in parts]
        regex = r"\s+".join(escaped)

    compiled = re.compile(regex, re.IGNORECASE)
    _neg_kw_regex_cache[key] = compiled
    return compiled


def detect_keywords(title: str, content: str) -> Tuple[List[str], str]:
    """Detect keywords and return (matched_keywords, confidence)."""
    text = f"{title} {content}"

    matched_keywords: List[str] = []
    confidence = "low"

    for kw in config.CURRENT_HIGH_KEYWORDS:
        if _pattern_for_keyword(kw).search(text):
            matched_keywords.append(kw)
            confidence = "high"

    if confidence != "high":
        for kw in config.CURRENT_MEDIUM_KEYWORDS:
            if _pattern_for_keyword(kw).search(text):
                matched_keywords.append(kw)
                confidence = "medium"

    if confidence == "low":
        for kw in config.CURRENT_LOW_KEYWORDS:
            if _pattern_for_keyword(kw).search(text):
                matched_keywords.append(kw)

    return matched_keywords, confidence


def check_negative_keywords(title: str, content: str, categories_text: Optional[str] = None) -> List[str]:
    """Return a list of matched negative keywords (may be empty)."""
    if not getattr(config, "NEGATIVE_FILTER_ENABLED", True):
        return []

    text = f"{title or ''} {content or ''} {categories_text or ''}"
    matched: List[str] = []

    for kw in getattr(config, "NEGATIVE_KEYWORDS", []):
        if _pattern_for_neg_keyword(kw).search(text):
            matched.append(kw)

    return matched


def extract_project_name(title: str, content: str) -> Optional[str]:
    """Extract project name from title + content using config patterns."""
    text = f"{title} {content}"
    candidates = []

    for pattern_info in config.PROJECT_NAME_PATTERNS:
        pattern = pattern_info["pattern"]
        score = pattern_info["score"]
        match_type = pattern_info["type"]

        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            name = match.strip()
            name_upper = name.upper()

            if not _is_valid_project_name(name, name_upper, match_type):
                continue

            if not _validate_context(text, name, match_type):
                continue

            quality_score = _calculate_name_quality_score(name, match_type)
            final_score = score + quality_score

            candidates.append({
                "name": name,
                "score": final_score,
                "type": match_type,
                "raw_score": score,
                "quality_score": quality_score,
            })

    if not candidates:
        return None

    best_candidate = max(candidates, key=lambda x: x["score"])
    if best_candidate["score"] >= 6:
        return best_candidate["name"]
    return None


def _is_valid_project_name(name: str, name_upper: str, match_type: Optional[str] = None) -> bool:
    if len(name) < 2 or len(name) > 25:
        return False
    if name.isdigit():
        return False
    if match_type == "ticker":
        return re.search(r"[A-Za-z]", name) is not None
    if name_upper in config.EXCLUDED_WORDS:
        return False
    if not re.search(r"[A-Za-z]", name):
        return False
    if any(fragment in name.lower() for fragment in ["http", "www", ".com", ".org", ".io"]):
        return False
    return True


def _validate_context(text: str, name: str, match_type: Optional[str]) -> bool:
    if match_type == "generic_quote":
        quote_pattern = rf'(?:^|[.!?]\s+|introducing\s+|announcing\s+|launching\s+)"{re.escape(name)}"'
        if not re.search(quote_pattern, text, re.IGNORECASE):
            return False

    name_context_pattern = rf"\b{re.escape(name)}\b.{{0,50}}"
    context_matches = re.findall(name_context_pattern, text, re.IGNORECASE)
    for context in context_matches:
        context_lower = context.lower()
        negative_contexts = [
            "click here",
            "read more",
            "learn more",
            "find out",
            "contact us",
            "follow us",
            "subscribe",
            "newsletter",
            "cookie",
            "privacy",
            "terms",
            "conditions",
        ]
        if any(neg_ctx in context_lower for neg_ctx in negative_contexts):
            return False
    return True


def _calculate_name_quality_score(name: str, match_type: Optional[str]) -> int:
    score = 0
    if 3 <= len(name) <= 15:
        score += 2
    elif len(name) <= 2:
        score -= 1

    if re.match(r"^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*$", name):
        score += 2
    elif re.match(r"^[A-Z]+$", name) and 2 <= len(name) <= 6:
        score += 1

    if match_type in ["branded", "ticker", "quoted_launch"]:
        score += 1

    if re.search(r"\d", name) and not re.match(r".*\s+v?\d+(\.\d+)*$", name):
        score -= 1
    return score

