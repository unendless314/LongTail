"""
AI 分析器工廠

提供統一的分析器創建介面，支援：
- 自動 Mock/Real 模式切換
- 環境變數配置
- 統一的錯誤處理
"""

import os
import logging
from typing import Union, Optional

from ai.base import AIConfig
from ai.title_analyzer import TitleAnalyzer
from ai.project_analyzer import ProjectAnalyzer

logger = logging.getLogger(__name__)


def create_analyzer(
    analyzer_type: str,
    mock_mode: Optional[bool] = None,
    **config_kwargs
) -> Union[TitleAnalyzer, ProjectAnalyzer]:
    """
    創建 AI 分析器
    
    Args:
        analyzer_type: 'title' 或 'project'
        mock_mode: 強制 Mock 模式，None 為自動檢測
        **config_kwargs: AIConfig 額外參數
    
    Returns:
        對應的分析器實例
    """
    # 自動檢測 Mock 模式
    if mock_mode is None:
        api_key = os.getenv('OPENAI_API_KEY')
        mock_mode = not api_key
        
        if mock_mode:
            logger.info("🤖 未檢測到 OPENAI_API_KEY，自動啟用 Mock 模式")
    
    # 創建配置
    config = AIConfig(
        api_key=os.getenv('OPENAI_API_KEY'),
        model_name=os.getenv('OPENAI_MODEL', 'gpt-5-mini'),  # 統一使用項目標準模型
        mock_mode=mock_mode,
        **config_kwargs
    )
    
    # 創建對應分析器
    if analyzer_type.lower() == 'title':
        return TitleAnalyzer(config)
    elif analyzer_type.lower() == 'project':
        return ProjectAnalyzer(config)
    else:
        raise ValueError(f"不支援的分析器類型: {analyzer_type}")


def create_title_analyzer(
    mock_mode: Optional[bool] = None,
    batch_size: int = 20,
    max_retries: int = 3,
    **kwargs
) -> TitleAnalyzer:
    """創建標題分析器的便捷方法"""
    return create_analyzer(
        'title',
        mock_mode=mock_mode,
        batch_size=batch_size,
        max_retries=max_retries,
        **kwargs
    )


def create_project_analyzer(
    mock_mode: Optional[bool] = None,
    batch_size: int = 5,  # 項目分析批量較小
    enable_batching: bool = True,
    max_retries: int = 3,
    **kwargs
) -> ProjectAnalyzer:
    """創建項目分析器的便捷方法"""
    return create_analyzer(
        'project',
        mock_mode=mock_mode,
        batch_size=batch_size,
        enable_batching=enable_batching,
        max_retries=max_retries,
        **kwargs
    )


def get_analyzer_stats(analyzer: Union[TitleAnalyzer, ProjectAnalyzer]) -> dict:
    """取得分析器統計資訊"""
    stats = analyzer.get_stats()
    stats['analyzer_type'] = analyzer.__class__.__name__
    return stats


def reset_all_stats(*analyzers) -> None:
    """重置所有分析器的統計"""
    for analyzer in analyzers:
        if hasattr(analyzer, 'reset_stats'):
            analyzer.reset_stats()
    
    logger.info(f"🔄 已重置 {len(analyzers)} 個分析器的統計")
    

# 便捷的全局實例（延遲初始化）
_title_analyzer_instance = None
_project_analyzer_instance = None


def get_global_title_analyzer(**kwargs) -> TitleAnalyzer:
    """取得全局標題分析器實例（單例模式）"""
    global _title_analyzer_instance
    
    if _title_analyzer_instance is None:
        _title_analyzer_instance = create_title_analyzer(**kwargs)
    
    return _title_analyzer_instance


def get_global_project_analyzer(**kwargs) -> ProjectAnalyzer:
    """取得全局項目分析器實例（單例模式）"""
    global _project_analyzer_instance
    
    if _project_analyzer_instance is None:
        _project_analyzer_instance = create_project_analyzer(**kwargs)
    
    return _project_analyzer_instance


def reset_global_instances() -> None:
    """重置全局實例（測試用）"""
    global _title_analyzer_instance, _project_analyzer_instance
    
    _title_analyzer_instance = None
    _project_analyzer_instance = None
    
    logger.info("🔄 全局分析器實例已重置")