from __future__ import annotations

import json
import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional, Generator
from dataclasses import dataclass, field

from .timezone import now_utc_iso


@dataclass
class EventLogger:
    """Context manager for structured event logging following LOGGING.md specs.
    
    Thread-safe event logging with proper LOGS_ROOT support.
    """
    
    run_id: str
    step: str
    events: List[Dict[str, Any]] = field(default_factory=list)
    logs_root: str = field(default_factory=lambda: os.getenv("LOGS_ROOT", "logs"))
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False)
    
    def __post_init__(self):
        """Initialize logs directory."""
        logs_dir = Path(self.logs_root)
        logs_dir.mkdir(parents=True, exist_ok=True)
        self.events_file = logs_dir / f"{self.run_id}.events.jsonl"
    
    def log_event(
        self,
        event: str,
        level: str = "info",
        message: Optional[str] = None,
        counts: Optional[Dict[str, int]] = None,
        durations_ms: Optional[Dict[str, int]] = None,
        cost: Optional[Dict[str, Any]] = None,
        file: Optional[Dict[str, str]] = None,
        **extra: Any
    ) -> None:
        """Log a structured event following LOGGING.md format.
        
        Args:
            event: Event name (required)
            level: Log level (info|warn|error, default: info)
            message: Human readable message
            counts: Count metrics (processed/succeeded/failed/skipped)
            durations_ms: Duration metrics (step_total/op)
            cost: Cost metrics (tokens_in/tokens_out/cost_usd)
            file: File paths (input_path/output_path)
            **extra: Additional event-specific fields
        """
        event_data = {
            "ts": now_utc_iso(),
            "level": level,
            "run_id": self.run_id,
            "step": self.step,
            "event": event
        }
        
        # Add optional fields if provided
        if message:
            event_data["message"] = message
        if counts:
            event_data["counts"] = counts
        if durations_ms:
            event_data["durations_ms"] = durations_ms
        if cost:
            event_data["cost"] = cost
        if file:
            event_data["file"] = file
        
        # Add any extra fields
        event_data.update(extra)
        
        # Thread-safe event recording
        with self._lock:
            self.events.append(event_data)
    
    def flush_events(self) -> None:
        """Write accumulated events to JSONL file (thread-safe)."""
        with self._lock:
            if not self.events:
                return
            
            events_to_write = self.events.copy()
            self.events.clear()
        
        # Write outside the lock to minimize contention
        with self.events_file.open("a", encoding="utf-8") as f:
            for event in events_to_write:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
    
    def __enter__(self) -> 'EventLogger':
        """Context manager entry."""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit - flush events on completion."""
        if exc_type:
            self.log_event(
                "step_error",
                level="error",
                message=f"Step {self.step} failed: {exc_val}",
                error_type=str(exc_type.__name__) if exc_type else None
            )
        
        self.flush_events()


@contextmanager
def step_logger(run_id: str, step: str, logs_root: Optional[str] = None) -> Generator[EventLogger, None, None]:
    """Convenience context manager for step-level logging.
    
    Usage:
        with step_logger(run_id, "step2") as logger:
            logger.log_event("crawl_batch_start", counts={"processed": 0})
            # ... processing ...
            logger.log_event("crawl_batch_complete", 
                           counts={"processed": 100, "succeeded": 95, "failed": 5},
                           durations_ms={"step_total": 30000})
    """
    if logs_root is None:
        logs_root = os.getenv("LOGS_ROOT", "logs")
    logger = EventLogger(run_id, step, logs_root=logs_root)
    
    # Log step start
    start_time = time.time()
    logger.log_event("step_start", message=f"Starting {step}")
    
    try:
        yield logger
    finally:
        # Log step completion with timing
        duration_ms = int((time.time() - start_time) * 1000)
        logger.log_event("step_complete", 
                        message=f"Completed {step}",
                        durations_ms={"step_total": duration_ms})
        # Flush events to file
        logger.flush_events()


# Convenience functions for common logging patterns
def log_batch_start(logger: EventLogger, batch_size: int) -> None:
    """Log batch processing start."""
    logger.log_event("batch_start", counts={"batch_size": batch_size})


def log_batch_progress(logger: EventLogger, processed: int, succeeded: int, failed: int, skipped: int = 0) -> None:
    """Log batch processing progress."""
    logger.log_event("batch_progress", 
                     counts={
                         "processed": processed,
                         "succeeded": succeeded, 
                         "failed": failed,
                         "skipped": skipped
                     })


def log_file_output(logger: EventLogger, output_path: str, record_count: int) -> None:
    """Log file output completion."""
    logger.log_event("file_written",
                     message=f"Wrote {record_count} records",
                     counts={"records": record_count},
                     file={"output_path": output_path})


def log_cost_summary(logger: EventLogger, tokens_in: int, tokens_out: int, cost_usd: float) -> None:
    """Log cost summary."""
    logger.log_event("cost_update",
                     cost={
                         "tokens_in": tokens_in,
                         "tokens_out": tokens_out, 
                         "cost_usd": cost_usd
                     })