from __future__ import annotations

import os
import gzip
import json
from pathlib import Path
from typing import Dict, List, Tuple

from ..utils.timezone import compact_ts, now_utc_iso


EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
EMPTY_CONTENT_PATH = f"data/content/{EMPTY_SHA256[:2]}/{EMPTY_SHA256}.txt.gz"


def ensure_empty_placeholder() -> None:
    p = Path(EMPTY_CONTENT_PATH)
    if p.exists():
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(p, "wb") as gz:
        gz.write(b"")


def write_step1(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    generated_at: str,
    input_file: str,
    params: Dict,
    items: List[Dict],
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    ts1 = compact_ts(generated_at)
    path = out_dir / f"step1_{ts1}_{paramhash6}_v{schema_version}.json"
    doc = {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:title_filter_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": params,
        },
        "relevant_articles": items,
    }
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def write_step2(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    input_file: str,
    items_step1: List[Dict],
) -> Tuple[Path, Path]:
    ensure_empty_placeholder()
    generated_at = now_utc_iso()
    ts2 = compact_ts(generated_at)
    jsonl_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.jsonl"
    meta_path = out_dir / f"step2_{ts2}_{paramhash6}_v{schema_version}.meta.json"

    with jsonl_path.open("w", encoding="utf-8") as f2:
        for it in items_step1:
            rec = {
                "id": it["id"],
                "title": it["title"],
                "url": it["url"],
                "publish_time": it["publish_time"],
                "source": it["source"],
                "relevance_score": it["relevance_score"],
                "urgency": it["urgency"],
                "confidence": it["confidence"],
                "project_name": it["project_name"],
                "content_path": EMPTY_CONTENT_PATH,
                "text_length": 0,
                "checksum_sha256": EMPTY_SHA256,
                "crawl_method": "dryrun",
                "crawl_success": False,
                "crawl_timestamp": now_utc_iso(),
                "extraction_metadata": {
                    "final_url": it["url"],
                    "status_code": 0,
                    "robots_allowed": False,
                },
            }
            f2.write(json.dumps(rec, ensure_ascii=False) + "\n")

    meta = {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:content_crawl_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": {
                "crawl_strategy": "dryrun",
                "max_concurrent": int(os.getenv("CONCURRENT_REQUESTS", "3")),
                "respect_robots": os.getenv("RESPECT_ROBOTS_TXT", "true").lower() == "true",
            },
        }
    }
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return jsonl_path, meta_path


def write_step3(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    input_file: str,
) -> Path:
    generated_at = now_utc_iso()
    ts3 = compact_ts(generated_at)
    path = out_dir / f"projects_{ts3}_{paramhash6}_v{schema_version}.json"
    doc = {
        "metadata": {
            "schema_version": schema_version,
            "producer": "phase6:project_analysis_task",
            "generated_at": generated_at,
            "run_id": run_id,
            "input_file": input_file,
            "params": {
                "processing_mode": os.getenv("PROCESSING_MODE", "balanced"),
                "analysis_batch_size": 1,
                "enable_batching": False,
            },
        },
        "projects": [],
    }
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
