"""
Step 1 writer for Phase 6 processing.

Handles writing title-filtered articles to JSON format.
"""
import json
from pathlib import Path
from typing import Dict, List, Optional

from ..utils.timezone import compact_ts
from ..utils.event_logger import EventLogger


def write_step1(
    out_dir: Path,
    run_id: str,
    paramhash6: str,
    schema_version: str,
    generated_at: str,
    input_file: str,
    params: Dict,
    items: List[Dict],
    logger: Optional[EventLogger] = None,
) -> Path:
    """
    Write Step 1 output with title-filtered articles.
    
    Args:
        out_dir: Output directory
        run_id: Run identifier
        paramhash6: Parameter hash (6 chars)
        schema_version: Schema version
        generated_at: Generation timestamp
        input_file: Input file path
        params: Processing parameters
        items: Filtered article items
        logger: Optional EventLogger for structured logging
        
    Returns:
        Path to written Step 1 JSON file
    """
    if logger:
        logger.log_event("step_start", 
                        message=f"Writing Step1 output",
                        counts={"articles_to_write": len(items)})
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
    
    if logger:
        logger.log_event("file_written", 
                        message=f"Step1 output written",
                        counts={"articles_written": len(items)},
                        file={"output_path": str(path)})
    
    return path