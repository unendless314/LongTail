from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Dict, Tuple


def compute_file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def read_prompt_version(prompt_path: Path) -> str:
    try:
        txt = prompt_path.read_text(encoding="utf-8")
    except Exception:
        return "0.0.0"
    if not txt.startswith("---"):
        return "0.0.0"
    end = txt.find("\n---", 3)
    if end == -1:
        return "0.0.0"
    header = txt[3:end]
    for line in header.splitlines():
        if line.strip().startswith("prompt_version:"):
            return line.split(":", 1)[1].strip()
    return "0.0.0"


def build_hash_basis(input_path: Path, dry_run: bool) -> Tuple[Dict, str]:
    processing_mode = os.getenv("PROCESSING_MODE", "balanced")
    model_s1 = os.getenv("OPENAI_MODEL_STEP1", "gpt-5-mini")
    model_s3 = os.getenv("OPENAI_MODEL_STEP3", "gpt-5-mini")
    try:
        threshold = float(os.getenv("LAYER1_THRESHOLD", "7"))
    except Exception:
        threshold = 7.0
    aggregation_policy = os.getenv("AGGREGATION_POLICY", "strong_only")
    try:
        concurrency = int(os.getenv("CONCURRENT_REQUESTS", "3"))
    except Exception:
        concurrency = 3
    try:
        crawl_timeout_s = int(os.getenv("CRAWL_TIMEOUT_S", "30"))
    except Exception:
        crawl_timeout_s = 30
    try:
        max_content_length = int(os.getenv("MAX_CONTENT_LENGTH", "50000"))
    except Exception:
        max_content_length = 50000
    
    # Step 2 crawling parameters
    crawl_mode = os.getenv("CRAWL_MODE", "stub")
    respect_robots = os.getenv("RESPECT_ROBOTS_TXT", "1").lower() in {"1", "true", "yes"}
    user_agent = os.getenv("USER_AGENT", "Mozilla/5.0 (compatible; Phase6Crawler/1.0)")
    allowed_content_types = os.getenv("ALLOWED_CONTENT_TYPES", "text/html,application/xhtml+xml,text/plain")
    try:
        max_html_bytes = int(os.getenv("MAX_HTML_BYTES", "500000"))
    except Exception:
        max_html_bytes = 500000
    try:
        retry_max = int(os.getenv("RETRY_MAX", "3"))
    except Exception:
        retry_max = 3

    prompts_dir = Path(os.getenv("PROMPTS_DIR", "config/prompts"))
    p_s1 = prompts_dir / os.getenv("PROMPT_STEP1_TEMPLATE", "step1_title_filter.prompt.j2")
    p_s3 = prompts_dir / os.getenv("PROMPT_STEP3_TEMPLATE", "step3_project_analysis.prompt.j2")
    pv1 = read_prompt_version(p_s1)
    pv3 = read_prompt_version(p_s3)

    if input_path and input_path.exists():
        input_sha = compute_file_sha256(input_path)
    else:
        input_sha = ""

    obj = {
        "input_file_sha256": input_sha,
        "processing_mode": processing_mode,
        "openai_model_step1": model_s1,
        "openai_model_step3": model_s3,
        "prompt_step1_version": pv1,
        "prompt_step3_version": pv3,
        "relevance_threshold": threshold,
        "dry_run": bool(dry_run),
        "aggregation_policy": aggregation_policy,
        "concurrency": concurrency,
        "crawl_timeout_s": crawl_timeout_s,
        "max_content_length": max_content_length,
        # Step 2 crawling parameters affect run_id  
        "crawl_mode": crawl_mode,
        "respect_robots_txt": respect_robots,
        "user_agent": user_agent,
        "allowed_content_types": allowed_content_types,
        "max_html_bytes": max_html_bytes,
        "retry_max": retry_max,
    }
    s = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    ph = hashlib.sha256(s.encode("utf-8")).hexdigest()[:6]
    return obj, ph

