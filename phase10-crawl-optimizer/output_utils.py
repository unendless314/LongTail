"""
Output helpers for file naming and headers.
"""

import re
from datetime import datetime
from typing import Literal

from models import URLRecord


def safe_filename(title: str, max_len: int) -> str:
    safe = re.sub(r'[^\w\s\-\u4e00-\u9fff]', '', title)
    safe = re.sub(r'[\s\-]+', '-', safe)
    return (safe[:max_len].strip('-') or 'untitled')


def build_file_path(url_record: URLRecord, content_type: Literal['raw', 'filtered'],
                    raw_dir: str, filtered_dir: str, max_len: int) -> str:
    filename = f"{url_record.id}_{safe_filename(url_record.title, max_len)}.md"
    output_dir = raw_dir if content_type == 'raw' else filtered_dir
    return f"{output_dir}/{filename}"


def add_file_header(url_record: URLRecord, content_type: str, markdown_content: str) -> str:
    header = f"""<!-- Phase 10 爬取結果 -->
<!-- URL: {url_record.url} -->
<!-- Type: {content_type} -->
<!-- Timestamp: {datetime.now().isoformat()} -->
<!-- Article ID: {url_record.id} -->
<!-- Title: {url_record.title} -->
<!-- Published: {url_record.published} -->
<!-- Result: {url_record.result} -->
<!-- Confidence: {url_record.confidence} -->

---

"""
    return header + markdown_content

