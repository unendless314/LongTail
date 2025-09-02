"""
Legacy workflow orchestration for Phase 6.

Contains the core business logic for executing Step 1-3 pipeline,
extracted from the original run.py main function.
"""

import json
import os
from pathlib import Path
from typing import Dict, List

from ...core.hash_basis import build_hash_basis
from ...core.input_adapter import process_csv
from ...utils.timezone import now_utc_iso, compact_ts
from ...utils.events import write_events
from ...writers.step_writers import write_step1, write_step2, write_step3
from ...ai.client import OpenAIClient
from ...version import SCHEMA_VERSION
from ..parsers.args import validate_steps, validate_crawl_mode


def run(args):
    """Main function that takes an args object (for CLI compatibility)."""
    # Parse and validate steps to run
    steps_to_run = validate_steps(args.steps)

    # Override CRAWL_MODE if specified
    if args.crawl_mode:
        validated_mode = validate_crawl_mode(args.crawl_mode)
        os.environ["CRAWL_MODE"] = validated_mode

    input_path = Path(args.input)
    if not input_path.exists():
        raise SystemExit(f"Input file not found: {input_path}")

    # Build param hash + run id
    hash_basis, paramhash6 = build_hash_basis(input_path, dry_run=args.dry_run)
    generated_at_step1 = now_utc_iso()
    run_id = f"{compact_ts(generated_at_step1)}-{paramhash6}"

    # Legacy events list (to be migrated to EventLogger)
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

    # Skip Step 1 processing if not in steps_to_run
    if 1 not in steps_to_run:
        # For non-Step 1 starts, try to detect input type
        if str(input_path).endswith('.json'):
            # Assume Step 1 output, load items
            with input_path.open('r', encoding='utf-8') as f:
                step1_data = json.load(f)
                items_step1 = step1_data.get('relevant_articles', [])
                used_map = {}
                counters = {"records_total": len(items_step1), "records_kept": len(items_step1), "records_skipped": 0}
        else:
            raise SystemExit("Error: Cannot start from Step 2/3 without Step 1 JSON input")
    else:
        # Input adapter (CSV → canonical + synthetic Step1 fields) 
        items_step1, used_map, counters, row_events = process_csv(
            input_path, tz_fb, threshold=float(os.getenv("LAYER1_THRESHOLD", "7"))
        )
        for e in row_events:
            e.update({"run_id": run_id, "step": "step1"})
            events.append(e)

    # AI integration for Step 1 filtering (only if Step 1 is being run)
    enable_ai = bool(int(os.getenv("ENABLE_STEP1_AI", "0"))) and 1 in steps_to_run
    ai_mode = os.getenv("STEP1_AI_MODE", "stub")
    
    if enable_ai and ai_mode == "live":
        try:
            # Check if we have a valid API key before initializing client
            if not os.getenv("OPENAI_API_KEY"):
                events.append({
                    "ts": now_utc_iso(),
                    "level": "warning", 
                    "run_id": run_id,
                    "step": "step1",
                    "event": "ai_disabled",
                    "reason": "missing_api_key"
                })
                print("Warning: ENABLE_STEP1_AI=1 but no OPENAI_API_KEY found. Proceeding without AI filtering.")
            else:
                # Initialize AI client after key validation
                ai_client = OpenAIClient()
                # Prepare articles for AI processing (only items with high enough relevance)
                ai_threshold = float(os.getenv("LAYER1_THRESHOLD", "7"))
                articles_for_ai = [
                    {"id": item["id"], "title": item["title"]} 
                    for item in items_step1 
                    if item.get("relevance_score", 0) >= ai_threshold
                ]
                
                if articles_for_ai:
                    ai_context = {
                        "run_id": run_id,
                        "threshold": ai_threshold,
                        "processing_mode": os.getenv("PROCESSING_MODE", "balanced")
                    }
                    
                    # Call AI for filtering
                    events.append({
                        "ts": now_utc_iso(),
                        "level": "info",
                        "run_id": run_id, 
                        "step": "step1",
                        "event": "ai_start",
                        "counts": {"articles_submitted": len(articles_for_ai)}
                    })
                    
                    ai_result = ai_client.call_step1_filter(articles_for_ai, ai_context)
                    
                    if ai_result.success:
                        # Process AI results and update items_step1
                        ai_results = ai_result.response.get("results", [])
                        ai_enhanced_count = 0
                        
                        # Prefer id-based join; fallback to sequential alignment
                        ai_map = {}
                        try:
                            ai_map = {int(r.get("id")): r for r in ai_results if isinstance(r.get("id"), int)}
                        except Exception:
                            ai_map = {}

                        if ai_map:
                            for item in items_step1:
                                if item.get("relevance_score", 0) < ai_threshold:
                                    continue
                                r = ai_map.get(int(item["id"]))
                                if not r:
                                    continue
                                item["relevance_score"] = r.get("relevance_score", item.get("relevance_score"))
                                item["urgency"] = r.get("urgency", item.get("urgency"))
                                item["confidence"] = r.get("confidence", item.get("confidence"))
                                item["project_name"] = r.get("project_name", item.get("project_name"))
                                ai_enhanced_count += 1
                        else:
                            # Fallback: sequential merge
                            ai_idx = 0
                            for item in items_step1:
                                if item.get("relevance_score", 0) >= ai_threshold and ai_idx < len(ai_results):
                                    r = ai_results[ai_idx]
                                    item["relevance_score"] = r.get("relevance_score", item.get("relevance_score"))
                                    item["urgency"] = r.get("urgency", item.get("urgency"))
                                    item["confidence"] = r.get("confidence", item.get("confidence"))
                                    item["project_name"] = r.get("project_name", item.get("project_name"))
                                    ai_enhanced_count += 1
                                    ai_idx += 1

                        # Apply threshold filter using AI-updated scores
                        before_cnt = len(items_step1)
                        items_step1 = [it for it in items_step1 if float(it.get("relevance_score", 0)) >= ai_threshold]
                        after_cnt = len(items_step1)
                        # Update counters to reflect AI filtering
                        counters["records_kept"] = after_cnt
                        counters["records_skipped"] = counters["records_total"] - after_cnt
                        
                        events.append({
                            "ts": now_utc_iso(),
                            "level": "info",
                            "run_id": run_id,
                            "step": "step1", 
                            "event": "ai_completed",
                            "ai_stats": {
                                "tokens_used": ai_result.tokens_used,
                                "cost_usd": ai_result.cost_usd,
                                "duration_ms": ai_result.duration_ms,
                                "enhanced_articles": ai_enhanced_count
                            }
                        })
                    else:
                        events.append({
                            "ts": now_utc_iso(),
                            "level": "error",
                            "run_id": run_id,
                            "step": "step1",
                            "event": "ai_failed", 
                            "error": ai_result.error
                        })
                        print(f"AI filtering failed: {ai_result.error}")
                
        except Exception as e:
            events.append({
                "ts": now_utc_iso(),
                "level": "error",
                "run_id": run_id,
                "step": "step1",
                "event": "ai_error",
                "error": str(e)
            })
            print(f"AI integration error: {str(e)}")
    elif enable_ai and ai_mode == "stub":
        # Stub mode - override with synthetic AI-like values and filter by threshold
        ai_threshold = float(os.getenv("LAYER1_THRESHOLD", "7"))
        for item in items_step1:
            if item.get("relevance_score", 0) >= ai_threshold:
                item["relevance_score"] = float(item.get("relevance_score", 0)) + 1.0
                item["urgency"] = "normal"
                item["confidence"] = "medium"
                item["project_name"] = item.get("project_name") or f"StubProject_{item['id']}"
        # Filter after applying stub
        items_step1 = [it for it in items_step1 if float(it.get("relevance_score", 0)) >= ai_threshold]
        counters["records_kept"] = len(items_step1)
        counters["records_skipped"] = counters["records_total"] - counters["records_kept"]

        events.append({
            "ts": now_utc_iso(),
            "level": "info",
            "run_id": run_id,
            "step": "step1", 
            "event": "ai_stub_applied",
            "message": "Using stub AI data for testing",
            "counts": {"after_ai_kept": counters["records_kept"]}
        })

    # Prepare output dir
    output_root = os.getenv("OUTPUT_ROOT", "data/output")
    out_dir = Path(output_root) / run_id
    out_dir.mkdir(parents=True, exist_ok=True)

    # Step 1 write (only if Step 1 is in steps_to_run)
    if 1 in steps_to_run:
        params_step1 = {
            "threshold": float(os.getenv("LAYER1_THRESHOLD", "7")),
            "processing_mode": os.getenv("PROCESSING_MODE", "balanced"),
            "dry_run": bool(args.dry_run),
            "input_tz_fallback": tz_fb,
            "used_headers_map": used_map,
            **counters,
            "hash_basis": hash_basis,
            "ai_enabled": enable_ai,
            "ai_mode": ai_mode,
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
    else:
        # Use input file as step1_path for later steps
        step1_path = input_path

    # Step 2 write (only if Step 2 is in steps_to_run)
    if 2 in steps_to_run:
        step2_path, step2_meta_path = write_step2(
            out_dir=out_dir,
            run_id=run_id,
            paramhash6=paramhash6,
            schema_version=SCHEMA_VERSION,
            input_file=str(step1_path),
            items_step1=items_step1,
            dry_run=args.dry_run,
        )
        
        # Read processing stats from metadata file for accurate reporting
        try:
            import json
            with step2_meta_path.open('r', encoding='utf-8') as f:
                meta_data = json.load(f)
            processing_stats = meta_data.get("processing_stats", {})
            step2_succeeded = processing_stats.get("successful_crawls", 0)
            step2_failed = processing_stats.get("failed_crawls", 0)
            step2_processed = processing_stats.get("total_processed", counters["records_kept"])
        except Exception:
            # Fallback to dry-run stats
            if args.dry_run:
                step2_succeeded = 0
                step2_failed = counters["records_kept"]
                step2_processed = counters["records_kept"]
            else:
                step2_succeeded = counters["records_kept"]
                step2_failed = 0
                step2_processed = counters["records_kept"]
        
        events.append({
            "ts": now_utc_iso(),
            "level": "info",
            "run_id": run_id,
            "step": "step2",
            "event": "written",
            "file": {"output_path": str(step2_path), "sidecar": str(step2_meta_path)},
            "counts": {"processed": step2_processed, "succeeded": step2_succeeded, "failed": step2_failed},
        })
    else:
        # Use input file as step2_path for Step 3
        if str(input_path).endswith('.jsonl'):
            step2_path = input_path
        else:
            step2_path = step1_path  # Fallback to step1 output

    # Step 3 write (only if Step 3 is in steps_to_run)
    if 3 in steps_to_run:
        step3_path = write_step3(
            out_dir=out_dir,
            run_id=run_id,
            paramhash6=paramhash6,
            schema_version=SCHEMA_VERSION,
            input_file=str(step2_path),
        )
        
        # Read Step 3 output to get project counts for accurate reporting
        try:
            with step3_path.open('r', encoding='utf-8') as f:
                step3_data = json.load(f)
            projects_count = len(step3_data.get('projects', []))
            analyzer_stats = step3_data.get('metadata', {}).get('analyzer_stats', {})
        except Exception:
            projects_count = 0
            analyzer_stats = {}
            
        events.append({
            "ts": now_utc_iso(),
            "level": "info",
            "run_id": run_id,
            "step": "step3",
            "event": "written",
            "file": {"output_path": str(step3_path)},
            "counts": {"processed": analyzer_stats.get("articles_grouped", 0), "succeeded": projects_count, "failed": 0},
            "analyzer_stats": analyzer_stats
        })

    write_events(run_id, events)
    print(f"Run completed. Outputs in {out_dir}")