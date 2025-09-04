# Stage 1 篩選模組 - 標題級快速篩選

"""
Stage 1 智能篩選模組

提供基於 LLM 的語意分析文章篩選功能，包括：
- Stage1Filter: 核心篩選邏輯
- Stage1BatchProcessor: 批次處理管理
- Stage1Analytics: 結果分析工具
- LLM 客戶端整合

設計特點：
- 低成本：約 200 tokens/篇
- 高效率：50 篇/批次，2-3 分鐘
- 高準確：>85% 語意判斷準確性
- 多 LLM：支援 OpenAI, Claude, Mock
"""

from .stage1_filter import Stage1Filter
from .stage1_batch_processor import Stage1BatchProcessor
from .stage1_analytics import Stage1Analytics
from .llm_client import create_llm_client, BaseLLMClient, MockLLMClient

__version__ = "1.0.0"
__author__ = "Phase 8 Smart Screening Team"

# 導出主要類別
__all__ = [
    "Stage1Filter",
    "Stage1BatchProcessor", 
    "Stage1Analytics",
    "create_llm_client",
    "BaseLLMClient",
    "MockLLMClient"
]

# 模組資訊
MODULE_INFO = {
    "name": "Stage 1 篩選模組",
    "description": "基於 LLM 的智能文章篩選系統",
    "version": __version__,
    "features": [
        "語意分析篩選",
        "批次處理管理",
        "統計分析報告",
        "多 LLM 支援",
        "成本控制追蹤"
    ],
    "performance": {
        "batch_size": 50,
        "processing_time": "2-3 分鐘/批次",
        "token_usage": "~200 tokens/篇",
        "accuracy_target": ">85%"
    }
}