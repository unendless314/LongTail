"""
Analytics layer for Phase 9 URL Crawler

分析展示層，負責數據分析和進度監控：
- 進度統計和展示
- 處理報告生成  
- 性能分析
- 事件模型和類型定義
"""

# Epic 7 Analytics Components
from .progress_reporter import ProgressReporter

# Event model and types (Epic 7)
from .events import (
    EventType,
    EventLevel, 
    EventCategory,
    EventRecord,
    RunContext,
    validate_event_type,
    validate_category,
    get_event_category
)

__all__ = [
    # Progress reporting
    'ProgressReporter',
    
    # Event system (Epic 7)
    'EventType',
    'EventLevel',
    'EventCategory', 
    'EventRecord',
    'RunContext',
    'validate_event_type',
    'validate_category',
    'get_event_category',
]