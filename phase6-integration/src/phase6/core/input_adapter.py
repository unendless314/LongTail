from __future__ import annotations

import csv
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

from ..utils.timezone import normalize_time, now_utc_iso


ALIASES: Dict[str, List[str]] = {
    "id": ["ID", "id"],
    "title": ["文章標題", "article_title", "title"],
    "url": ["文章URL", "article_url", "url"],
    "publish_time": ["發布時間", "published", "publish_time"],
    "source": ["來源", "source_title", "source"],
    "project_name": ["項目名稱", "project_name"],
    # hints
    "detected_at": ["發現時間", "detected_at"],
    "keywords_matched": ["關鍵詞", "keywords_matched"],
    "phase1_confidence": ["信心度"],
}


def map_headers(headers: List[str]) -> Dict[str, Optional[str]]:
    lower = {h.lower().strip(): h for h in headers}
    mapping: Dict[str, Optional[str]] = {}
    for canon, alist in ALIASES.items():
        found = None
        for a in alist:
            key = a.lower().strip()
            if key in lower:
                found = lower[key]
                break
        mapping[canon] = found
    return mapping


def ensure_url(u: str) -> Optional[str]:
    if not u:
        return None
    s = u.strip()
    if not s:
        return None
    def ok(x: str) -> bool:
        try:
            p = urlparse(x)
            return bool(p.scheme) and bool(p.netloc)
        except Exception:
            return False
    if ok(s):
        return s
    if ok("https://" + s):
        return "https://" + s
    return None


def process_csv(input_path: Path, tz_fb: str, *, threshold: float = 7.0) -> Tuple[List[Dict], Dict, Dict, List[Dict]]:
    """Read CSV and produce Step1 items with synthetic fields (dry-run policy).

    Returns: (items_step1, used_headers_map, counters, row_events)
    """
    with input_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        used_map = map_headers(headers)

        total = kept = skipped = 0
        items_step1: List[Dict] = []
        seen_ids = set()
        events: List[Dict] = []

        for idx, row in enumerate(reader, start=2):
            total += 1

            def get(field: str) -> Optional[str]:
                h = used_map.get(field)
                return (row.get(h) if h else None)

            # id
            try:
                id_val_raw = (get("id") or "").strip()
                id_val = int(id_val_raw)
                if id_val <= 0:
                    raise ValueError
            except Exception:
                events.append({"ts": now_utc_iso(), "level": "warn", "event": "row_skipped_bad_id", "row": idx})
                skipped += 1
                continue

            if id_val in seen_ids:
                events.append({"ts": now_utc_iso(), "level": "warn", "event": "duplicate_id", "row": idx, "id": id_val})
                skipped += 1
                continue
            seen_ids.add(id_val)

            title = (get("title") or "").strip()
            if not title:
                events.append({"ts": now_utc_iso(), "level": "warn", "event": "row_skipped_missing_title", "row": idx})
                skipped += 1
                continue

            url = ensure_url(get("url") or "")
            if not url:
                events.append({"ts": now_utc_iso(), "level": "warn", "event": "row_skipped_invalid_url", "row": idx})
                skipped += 1
                continue

            pub_time = normalize_time(get("publish_time") or "", tz_fb)
            if not pub_time:
                events.append({"ts": now_utc_iso(), "level": "warn", "event": "row_skipped_bad_time", "row": idx})
                skipped += 1
                continue

            source = (get("source") or "").strip()
            if not source:
                # Fallback to netloc
                from urllib.parse import urlparse as up
                p = up(url)
                source = p.netloc.replace("www.", "")

            pn_raw = (get("project_name") or "").strip()
            project_name = pn_raw if (pn_raw and pn_raw.lower() != "unknown") else None

            # Dry-run synthetic policy
            kw = (get("keywords_matched") or "").lower()
            urgency = "launch" if "launch" in kw else "normal"
            confidence = "medium"

            items_step1.append({
                "id": id_val,
                "title": title,
                "url": url,
                "publish_time": pub_time,
                "source": source,
                "relevance_score": float(threshold) + 0.5,  # Slightly above threshold for synthetic data
                "urgency": urgency,
                "confidence": confidence,
                "project_name": project_name,
            })
            kept += 1

    counters = {"records_total": total, "records_kept": kept, "records_skipped": skipped}
    return items_step1, used_map, counters, events

