#!/usr/bin/env python3
import argparse
import json
import os
import sys
from pathlib import Path
from typing import Dict, List

from dotenv import load_dotenv

# Ensure 'src' package is importable when running as a script
sys.path.append(str(Path(__file__).resolve().parent))

from src.phase6.core.hash_basis import build_hash_basis
from src.phase6.core.input_adapter import process_csv
from src.phase6.utils.events import write_events
from src.phase6.utils.timezone import now_utc_iso, compact_ts
from src.phase6.writers.step_writers import write_step1, write_step2, write_step3


SCHEMA_VERSION = "1.0.0"


def load_env() -> None:
    load_dotenv(override=False)


def main():
    load_env()

    ap = argparse.ArgumentParser(description="Phase 6 runner (minimal dry-run)")
    ap.add_argument("--input", required=True, help="Input CSV path")
    ap.add_argument("--dry-run", action="store_true", help="Enable dry-run synthetic mode")
    ap.add_argument("--format", default="json", help="Compatibility flag (ignored): json")
    ap.add_argument("--export-format", default=os.getenv("CLI_EXPORT_FORMAT", "none"), help="Optional human-readable export (csv/none)")
    args = ap.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        raise SystemExit(f"Input file not found: {input_path}")

    # Build param hash + run id
    hash_basis, paramhash6 = build_hash_basis(input_path, dry_run=args.dry_run)
    generated_at_step1 = now_utc_iso()
    run_id = f"{compact_ts(generated_at_step1)}-{paramhash6}"

    events: List[Dict] = []
    events.append({
        "ts": generated_at_step1,
        "level": "info",
        "run_id": run_id,
        "step": "step1",
        "event": "start",
        "file": {"input_path": str(input_path)}
    })

    tz_fb = os.getenv("INPUT_TZ_FALLBACK", "+00:00")

    # Input adapter (CSV → canonical + synthetic Step1 fields)
    items_step1, used_map, counters, row_events = process_csv(
        input_path, tz_fb, threshold=float(os.getenv("LAYER1_THRESHOLD", "7"))
    )
    for e in row_events:
        e.update({"run_id": run_id, "step": "step1"})
        events.append(e)

    # Prepare output dir
    out_dir = Path("data/output") / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # Step 1 write
    params_step1 = {
        "threshold": float(os.getenv("LAYER1_THRESHOLD", "7")),
        "processing_mode": os.getenv("PROCESSING_MODE", "balanced"),
        "dry_run": bool(args.dry_run),
        "input_tz_fallback": tz_fb,
        "used_headers_map": used_map,
        **counters,
        "hash_basis": hash_basis,
    }
    step1_path = write_step1(
        out_dir=out_dir,
        run_id=run_id,
        paramhash6=paramhash6,
        schema_version=SCHEMA_VERSION,
        generated_at=generated_at_step1,
        input_file=str(input_path),
        params=params_step1,
        items=items_step1,
    )
    events.append({
        "ts": now_utc_iso(),
        "level": "info",
        "run_id": run_id,
        "step": "step1",
        "event": "written",
        "file": {"output_path": str(step1_path)},
        "counts": {"processed": counters["records_total"], "succeeded": counters["records_kept"], "failed": counters["records_skipped"]},
    })

    # Step 2 dry-run write
    step2_path, step2_meta_path = write_step2(
        out_dir=out_dir,
        run_id=run_id,
        paramhash6=paramhash6,
        schema_version=SCHEMA_VERSION,
        input_file=str(step1_path),
        items_step1=items_step1,
    )
    events.append({
        "ts": now_utc_iso(),
        "level": "info",
        "run_id": run_id,
        "step": "step2",
        "event": "written",
        "file": {"output_path": str(step2_path), "sidecar": str(step2_meta_path)},
        "counts": {"processed": counters["records_kept"], "succeeded": 0, "failed": counters["records_kept"]},
    })

    # Step 3 dry-run write (empty)
    step3_path = write_step3(
        out_dir=out_dir,
        run_id=run_id,
        paramhash6=paramhash6,
        schema_version=SCHEMA_VERSION,
        input_file=str(step2_path),
    )
    events.append({
        "ts": now_utc_iso(),
        "level": "info",
        "run_id": run_id,
        "step": "step3",
        "event": "written",
        "file": {"output_path": str(step3_path)},
        "counts": {"processed": 0, "succeeded": 0, "failed": 0},
    })

    write_events(run_id, events)
    print(f"Run completed. Outputs in {out_dir}")


if __name__ == "__main__":
    main()
