from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List


def write_events(run_id: str, events: List[Dict]) -> None:
    import os
    logs_root = os.getenv("LOGS_ROOT", "logs")
    logs_dir = Path(logs_root)
    logs_dir.mkdir(parents=True, exist_ok=True)
    out = logs_dir / f"{run_id}.events.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for e in events:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

