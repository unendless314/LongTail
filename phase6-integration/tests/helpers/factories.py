"""
Factory helpers for constructing common test objects and payloads.
"""
from __future__ import annotations

from dataclasses import asdict
from typing import Dict, Optional, Any

from src.phase6.core.contracts import Step2Record


def make_step2_item(
    id: int = 1,
    title: str = "Example Article",
    url: str = "https://example.com/article",
    publish_time: str = "2025-01-01T00:00:00Z",
    source: str = "example",
    relevance_score: float = 8.0,
    urgency: str = "normal",
    confidence: str = "high",
    project_name: Optional[str] = "ExampleProject",
) -> Dict[str, Any]:
    return {
        "id": id,
        "title": title,
        "url": url,
        "publish_time": publish_time,
        "source": source,
        "relevance_score": relevance_score,
        "urgency": urgency,
        "confidence": confidence,
        "project_name": project_name,
    }


def make_step2_record(
    item: Optional[Dict[str, Any]] = None,
    *,
    content_path: str = "data/content/00/empty.txt.gz",
    text_length: int = 123,
    checksum_sha256: str = "deadbeef" * 8,
    crawl_method: str = "stub",
    crawl_success: bool = True,
    crawl_timestamp: str = "2025-01-01T01:00:00Z",
    extraction_metadata: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    item = item or make_step2_item()
    record = Step2Record(
        id=item["id"],
        title=item["title"],
        url=item["url"],
        publish_time=item["publish_time"],
        source=item["source"],
        relevance_score=item["relevance_score"],
        urgency=item["urgency"],
        confidence=item["confidence"],
        project_name=item.get("project_name"),
        content_path=content_path,
        text_length=text_length,
        checksum_sha256=checksum_sha256,
        crawl_method=crawl_method,
        crawl_success=crawl_success,
        crawl_timestamp=crawl_timestamp,
        extraction_metadata=extraction_metadata or {},
    )
    return record.to_dict()

