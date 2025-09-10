"""
EventStorage - Structured event logging with JSONL format.
Implementation follows architect requirements for Epic 7.
"""

import os
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

from src.analytics.events import (
    EventRecord, 
    EventType, 
    EventLevel, 
    EventCategory,
    validate_event_type, 
    validate_category, 
    get_event_category
)
from src.config import Config


class EventStorage:
    """
    Event storage with JSONL format and daily file rotation.
    
    File layout: data/logs/{category}/events-YYYY-MM-DD.jsonl
    Format: {ts_iso, run_id, batch_id, type, article_id, level, ctx}
    """
    
    def __init__(self, logs_dir: Optional[str] = None, config: Optional[Config] = None):
        """
        Initialize event storage.
        
        Args:
            logs_dir: Log directory path (None to use config.LOGS_DIR)
            config: Configuration instance (None to create new one)
        """
        self.config = config or Config()
        self.logs_dir = Path(logs_dir or self.config.LOGS_DIR)
        self.logger = logging.getLogger('phase9.storage.event')
        
        # Create logs directory if it doesn't exist
        try:
            self.logs_dir.mkdir(parents=True, exist_ok=True)
            self.logger.debug(f"Event storage initialized at: {self.logs_dir}")
        except OSError as e:
            self.logger.warning(f"Failed to create logs directory {self.logs_dir}: {e}")
    
    def log_event(self, 
                 event_type: str, 
                 article_id: Optional[int],
                 context: Dict[str, Any],
                 category: str = "system",
                 run_id: Optional[str] = None,
                 batch_id: Optional[str] = None,
                 level: str = "info") -> None:
        """
        Record structured event to JSONL file.
        
        Args:
            event_type: Event type string (must be valid EventType)
            article_id: Associated article ID (None for batch/system events)
            context: Event context data
            category: Event category (system, crawl, llm, storage)
            run_id: Execution run ID (optional)
            batch_id: Batch ID (optional)  
            level: Event level (debug, info, warning, error)
        """
        # No-op if event logging is disabled (architect requirement for A/B testing)
        if not self.config.ENABLE_EVENT_LOGGING:
            return
            
        try:
            # Validate inputs
            event_type_enum = validate_event_type(event_type)
            category_enum = validate_category(category)
            level_enum = EventLevel(level.lower())
            
            # Auto-detect category if not specified correctly
            if category == "system":
                category_enum = get_event_category(event_type_enum)
            
            # Create event record
            event_record = EventRecord.create(
                event_type=event_type_enum,
                run_id=run_id or "unknown",
                level=level_enum,
                batch_id=batch_id,
                article_id=article_id,
                context=context
            )
            
            # Truncate context to prevent log explosion (2KB limit)
            event_record = event_record.truncate_context(max_size=2048)
            
            # Write to appropriate file
            self._write_event_to_file(event_record, category_enum)
            
        except Exception as e:
            # Architect requirement: failure fallback to logging.warning, don't interrupt main flow
            self.logger.warning(f"Failed to log event {event_type} for article {article_id}: {e}")
    
    def _write_event_to_file(self, event_record: EventRecord, category: EventCategory) -> None:
        """
        Write event record to category-specific JSONL file.
        
        Args:
            event_record: Event record to write
            category: Event category for file organization
        """
        # Create category directory
        category_dir = self.logs_dir / category.value
        category_dir.mkdir(exist_ok=True)
        
        # Generate filename with daily rotation
        date_str = datetime.now().strftime('%Y-%m-%d')
        filename = f"events-{date_str}.jsonl"
        filepath = category_dir / filename
        
        # Write with sync strategy: append + flush (architect requirement)
        try:
            with open(filepath, 'a', encoding='utf-8') as f:
                f.write(event_record.to_jsonl_line() + '\n')
                f.flush()  # Ensure immediate write to disk
                
        except OSError as e:
            # Log to Python logger as fallback
            self.logger.warning(f"Failed to write event to {filepath}: {e}")
    
    def log_process_started(self, article_id: int, url: str, title: str, 
                           run_id: str, batch_id: str) -> None:
        """Convenience method for process started events."""
        self.log_event(
            event_type=EventType.PROCESS_STARTED.value,
            article_id=article_id,
            context={'url': url, 'title': title},
            category=EventCategory.SYSTEM.value,
            run_id=run_id,
            batch_id=batch_id,
            level=EventLevel.INFO.value
        )
    
    def log_process_completed(self, article_id: int, unit_processing_time: float, 
                             success: bool, run_id: str, batch_id: str) -> None:
        """Convenience method for process completed events."""
        event_type = EventType.PROCESS_COMPLETED if success else EventType.PROCESS_FAILED
        self.log_event(
            event_type=event_type.value,
            article_id=article_id,
            context={'unit_processing_time': unit_processing_time, 'success': success},
            category=EventCategory.SYSTEM.value,
            run_id=run_id,
            batch_id=batch_id,
            level=EventLevel.INFO.value if success else EventLevel.ERROR.value
        )
    
    def log_crawl_event(self, event_type: EventType, article_id: int, 
                       run_id: str, batch_id: str, context: Dict[str, Any]) -> None:
        """Convenience method for crawl-related events."""
        level = EventLevel.ERROR if 'failed' in event_type.value else EventLevel.INFO
        self.log_event(
            event_type=event_type.value,
            article_id=article_id,
            context=context,
            category=EventCategory.CRAWL.value,
            run_id=run_id,
            batch_id=batch_id,
            level=level.value
        )
    
    def log_llm_event(self, event_type: EventType, article_id: int,
                     run_id: str, batch_id: str, context: Dict[str, Any]) -> None:
        """Convenience method for LLM-related events."""
        level = EventLevel.ERROR if 'failed' in event_type.value else EventLevel.INFO
        self.log_event(
            event_type=event_type.value,
            article_id=article_id,
            context=context,
            category=EventCategory.LLM.value,
            run_id=run_id,
            batch_id=batch_id,
            level=level.value
        )
    
    def log_storage_event(self, event_type: EventType, article_id: int,
                         run_id: str, batch_id: str, context: Dict[str, Any]) -> None:
        """Convenience method for storage-related events."""
        level = EventLevel.ERROR if 'failed' in event_type.value else EventLevel.INFO
        self.log_event(
            event_type=event_type.value,
            article_id=article_id,
            context=context,
            category=EventCategory.STORAGE.value,
            run_id=run_id,
            batch_id=batch_id,
            level=level.value
        )
    
    def log_batch_event(self, event_type: EventType, run_id: str, batch_id: str, 
                       context: Dict[str, Any]) -> None:
        """Convenience method for batch-level events."""
        self.log_event(
            event_type=event_type.value,
            article_id=None,  # Batch events don't have article_id
            context=context,
            category=EventCategory.SYSTEM.value,
            run_id=run_id,
            batch_id=batch_id,
            level=EventLevel.INFO.value
        )