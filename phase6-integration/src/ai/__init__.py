"""
Phase 6 AI 分析模組

提供統一的 AI 分析介面，支援：
- Step 1: 標題篩選分析 (TitleAnalyzer)
- Step 3: 深度項目分析 (ProjectAnalyzer)
- Mock 和 Real 實作切換
- 統一的重試、超時、分批計費機制
- Token 計算和成本追蹤

設計原則：
- 介面抽象：通過環境變數或參數切換 Mock/Real 實作
- 統一錯誤處理：重試機制、超時控制、API 限流處理
- 透明成本追蹤：每次調用都記錄 token 使用和成本
"""

from .base import AIAnalyzer, AIConfig, AIResponse
from .title_analyzer import TitleAnalyzer
from .project_analyzer import ProjectAnalyzer
from .factory import create_analyzer

__all__ = [
    'AIAnalyzer',
    'AIConfig', 
    'AIResponse',
    'TitleAnalyzer',
    'ProjectAnalyzer',
    'create_analyzer'
]