"""
Event Model and Types for Phase 9 Observability System.
Separates event concerns from error types as recommended by architect.
"""

import json
import uuid
from datetime import datetime
from dataclasses import dataclass, asdict
from enum import Enum
from typing import Dict, Any, Optional, Union


class EventType(Enum):
    """Standard event types for system observability."""
    
    # System processing flow events
    PROCESS_STARTED = "process_started"
    PROCESS_COMPLETED = "process_completed" 
    PROCESS_FAILED = "process_failed"
    
    # Crawl related events
    CRAWL_SUCCESS = "crawl_success"
    CRAWL_FAILED = "crawl_failed"
    CRAWL_RETRY = "crawl_retry"
    
    # LLM processing events
    LLM_SUCCESS = "llm_success"
    LLM_FAILED = "llm_failed"
    
    # Storage events
    RAW_STORAGE_SUCCESS = "raw_storage_success"
    PROCESSED_STORAGE_SUCCESS = "processed_storage_success"
    STORAGE_FAILED = "storage_failed"
    
    # System state events
    BATCH_STARTED = "batch_started"
    BATCH_COMPLETED = "batch_completed"


class EventLevel(Enum):
    """Event severity levels."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class EventCategory(Enum):
    """Event categorization for log organization."""
    SYSTEM = "system"
    CRAWL = "crawl"
    LLM = "llm"
    STORAGE = "storage"


@dataclass
class EventRecord:
    """
    Standard event record structure for JSONL logging.
    Format: {ts_iso, run_id, batch_id, type, article_id, level, ctx}
    """
    ts_iso: str                    # ISO timestamp
    run_id: str                    # Run UUID for this execution
    batch_id: Optional[str]        # Batch UUID for this batch (None for system events)
    type: str                      # EventType.value
    article_id: Optional[int]      # Article ID (None for batch/system events) 
    level: str                     # EventLevel.value
    ctx: Dict[str, Any]           # Event context data
    
    @classmethod
    def create(cls,
               event_type: EventType,
               run_id: str,
               level: EventLevel = EventLevel.INFO,
               batch_id: Optional[str] = None,
               article_id: Optional[int] = None,
               context: Optional[Dict[str, Any]] = None) -> 'EventRecord':
        """
        Create a new event record with current timestamp.
        
        Args:
            event_type: Type of event
            run_id: Current execution run ID
            level: Event severity level 
            batch_id: Current batch ID (optional)
            article_id: Article ID for article-specific events (optional)
            context: Additional context data (optional)
        """
        return cls(
            ts_iso=datetime.now().isoformat(),
            run_id=run_id,
            batch_id=batch_id,
            type=event_type.value,
            article_id=article_id,
            level=level.value,
            ctx=context or {}
        )
    
    def to_jsonl_line(self) -> str:
        """Convert to JSONL format string for logging."""
        # Use ensure_ascii=False to preserve original text as architect requested
        return json.dumps(asdict(self), ensure_ascii=False, separators=(',', ':'))
    
    def truncate_context(self, max_size: int = 2048) -> 'EventRecord':
        """
        Truncate context data to prevent log explosion.
        Architect requirement: 2KB limit with truncated marker.
        """
        if not self.ctx:
            return self
            
        # Serialize context to measure size
        ctx_json = json.dumps(self.ctx, ensure_ascii=False)
        
        if len(ctx_json.encode('utf-8')) <= max_size:
            return self
            
        # Truncate and mark as truncated
        truncated_ctx = dict(self.ctx)
        truncated_ctx['_truncated'] = True
        truncated_ctx['_original_size'] = len(ctx_json)
        
        # Remove items until we're under the limit
        while True:
            ctx_json = json.dumps(truncated_ctx, ensure_ascii=False)
            if len(ctx_json.encode('utf-8')) <= max_size:
                break
                
            # Remove the largest non-meta key
            non_meta_keys = [k for k in truncated_ctx.keys() if not k.startswith('_')]
            if not non_meta_keys:
                break
                
            largest_key = max(non_meta_keys, key=lambda k: len(str(truncated_ctx[k])))
            del truncated_ctx[largest_key]
        
        # Return new instance with truncated context
        return EventRecord(
            ts_iso=self.ts_iso,
            run_id=self.run_id,
            batch_id=self.batch_id,
            type=self.type,
            article_id=self.article_id,
            level=self.level,
            ctx=truncated_ctx
        )


class RunContext:
    """Manages run_id and batch_id generation and tracking."""
    
    def __init__(self):
        """Initialize with new run ID."""
        self.run_id = str(uuid.uuid4())
        self._current_batch_id: Optional[str] = None
    
    def new_batch(self) -> str:
        """Generate new batch ID and set as current."""
        self._current_batch_id = str(uuid.uuid4())
        return self._current_batch_id
    
    def get_current_batch_id(self) -> Optional[str]:
        """Get current batch ID."""
        return self._current_batch_id
    
    def create_event(self,
                     event_type: EventType,
                     level: EventLevel = EventLevel.INFO,
                     article_id: Optional[int] = None,
                     context: Optional[Dict[str, Any]] = None) -> EventRecord:
        """
        Convenience method to create event with current run/batch context.
        
        Args:
            event_type: Type of event to create
            level: Event severity level
            article_id: Article ID for article-specific events
            context: Additional context data
        """
        return EventRecord.create(
            event_type=event_type,
            run_id=self.run_id,
            batch_id=self._current_batch_id,
            level=level,
            article_id=article_id,
            context=context
        )


def validate_event_type(event_type_str: str) -> EventType:
    """
    Validate event type string and return EventType enum.
    
    Args:
        event_type_str: String representation of event type
        
    Returns:
        EventType enum value
        
    Raises:
        ValueError: If event type is not recognized
    """
    try:
        return EventType(event_type_str)
    except ValueError:
        valid_types = [et.value for et in EventType]
        raise ValueError(f"Invalid event type '{event_type_str}'. Valid types: {valid_types}")


def validate_category(category_str: str) -> EventCategory:
    """
    Validate category string and return EventCategory enum.
    
    Args:
        category_str: String representation of category
        
    Returns:
        EventCategory enum value
        
    Raises:
        ValueError: If category is not recognized
    """
    try:
        return EventCategory(category_str)
    except ValueError:
        valid_categories = [ec.value for ec in EventCategory]
        raise ValueError(f"Invalid category '{category_str}'. Valid categories: {valid_categories}")


# Event type to category mapping for automatic categorization
EVENT_CATEGORY_MAP = {
    EventType.PROCESS_STARTED: EventCategory.SYSTEM,
    EventType.PROCESS_COMPLETED: EventCategory.SYSTEM,
    EventType.PROCESS_FAILED: EventCategory.SYSTEM,
    EventType.BATCH_STARTED: EventCategory.SYSTEM,
    EventType.BATCH_COMPLETED: EventCategory.SYSTEM,
    
    EventType.CRAWL_SUCCESS: EventCategory.CRAWL,
    EventType.CRAWL_FAILED: EventCategory.CRAWL,
    EventType.CRAWL_RETRY: EventCategory.CRAWL,
    
    EventType.LLM_SUCCESS: EventCategory.LLM,
    EventType.LLM_FAILED: EventCategory.LLM,
    
    EventType.RAW_STORAGE_SUCCESS: EventCategory.STORAGE,
    EventType.PROCESSED_STORAGE_SUCCESS: EventCategory.STORAGE,
    EventType.STORAGE_FAILED: EventCategory.STORAGE,
}


def get_event_category(event_type: EventType) -> EventCategory:
    """Get the appropriate category for an event type."""
    return EVENT_CATEGORY_MAP.get(event_type, EventCategory.SYSTEM)