"""
Phase 6 Luigi 工作流任務模組

提供基於 Luigi 的分散式任務執行框架：
- Step 1: 批量標題篩選任務
- Step 2: 智能爬蟲內容獲取任務  
- Step 3: 深度項目分析任務
- 全流程編排和檢查點管理

設計原則：
- 任務原子性：每個任務獨立可重試
- 斷點續傳：支援中斷後從檢查點恢復
- 依賴管理：任務間自動依賴解析
- 成本控制：預算限制和智能批量優化
"""

from .base_task import Phase6Task, CheckpointMixin
from .title_filter_task import TitleFilterTask
from .content_crawl_task import ContentCrawlTask  
from .project_analysis_task import ProjectAnalysisTask
from .pipeline_task import Phase6Pipeline

__all__ = [
    'Phase6Task',
    'CheckpointMixin', 
    'TitleFilterTask',
    'ContentCrawlTask',
    'ProjectAnalysisTask',
    'Phase6Pipeline'
]