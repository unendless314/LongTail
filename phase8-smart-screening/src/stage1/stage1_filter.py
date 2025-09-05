#!/usr/bin/env python3
"""
Stage 1 篩選器 - 標題級快速篩選

基於文章標題、摘要、發布資訊進行語意分析，
快速篩選出與「新加密貨幣項目發布」相關的文章。

設計特點：
- 低成本：約 200 tokens/篇
- 高速度：50 篇/批次，2-3 分鐘
- 高精度：>85% 語意判斷準確性
"""

from typing import Dict, List, Optional, Any
from datetime import datetime
import logging

from utils.config_loader import get_config
from .components.prompt_config import PromptConfig
from .components.llm_adapter import FilterLLMAdapter
from .components.batch_strategy import BatchProcessingStrategy
from .components.database_manager import FilterDatabaseManager

logger = logging.getLogger(__name__)

class Stage1Filter:
    """階段1篩選器 - 標題級語意篩選"""
    
    def __init__(self, llm_client: Any, db_path: str = "data/index.db", system_prompt: str = "", max_tokens: int = None):
        """
        初始化篩選器
        
        Args:
            llm_client: LLM 客戶端 (OpenAI/Claude 等)
            db_path: 資料庫路徑
            system_prompt: 系統提示詞 (可選，從配置讀取)
            max_tokens: 最大 token 限制 (可選，從配置讀取)
        """
        self.llm_client = llm_client
        self.db_path = db_path
        if not self.db_path:
            raise ValueError("資料庫路徑不能為空")

        # 使用組件載入配置與提示詞
        self.config_manager = PromptConfig()
        self.system_prompt = self.config_manager.load_system_prompt(system_prompt)

        # 使用 LLMParams 載入 LLM 配置 (取代舊邏輯)
        try:
            from .components.llm_params import LLMParams
            params = LLMParams.get_llm_params(self.llm_client)
            self.max_tokens = max_tokens if max_tokens is not None else params['max_tokens']
            self.temperature = params['temperature']
        except Exception as e:
            logger.warning(f"LLMParams 載入失敗，使用回退邏輯: {e}")
            # 回退到舊邏輯
            try:
                cfg = get_config()
                model_name = (getattr(self.llm_client, 'model_name', '') or '').lower()
                provider = 'claude' if 'claude' in model_name else 'openai'
                llm_cfg = cfg.get_llm_config(provider)
                self.max_tokens = max_tokens if max_tokens is not None else (llm_cfg.get('max_tokens') or 200)
                temp = llm_cfg.get('temperature', 0.1)
                # Model-specific rule: gpt-5-mini requires temperature = 1
                norm = model_name.replace('_', '-')
                if 'gpt-5-mini' in norm or 'gpt5-mini' in norm:
                    temp = 1.0
                self.temperature = temp
            except Exception:
                self.max_tokens = max_tokens if max_tokens is not None else 200
                self.temperature = 1.0 if 'gpt-5-mini' in (getattr(self.llm_client, 'model_name', '') or '').lower() else 0.1

        # 初始化策略與適配器
        self.llm_adapter = FilterLLMAdapter(self.llm_client)
        self.strategy = BatchProcessingStrategy(
            self.llm_adapter,
            self.system_prompt,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
        )
        self.db_manager = FilterDatabaseManager(self.db_path)
    
    # 已由 PromptConfig 與 LLMParams 承擔配置與提示詞載入邏輯
    
    def filter_articles(self, articles_batch: List[Dict], use_batch_mode: bool = True) -> List[Dict]:
        """
        批次處理文章篩選 - 支援批量推理和逐一處理兩種模式
        
        Args:
            articles_batch: 文章清單，每個包含 id, title, url, lead, published
            use_batch_mode: 是否使用批量推理模式 (True=批量, False=逐一)
            
        Returns:
            List[Dict]: 篩選結果清單
        """
        return self.strategy.execute_filtering(articles_batch, use_batch_mode)
    
    # 已由策略與適配器物件執行具體操作
    
    def update_article_status(self, results: List[Dict]) -> bool:
        """
        更新文章的階段1處理狀態
        
        Args:
            results: 篩選結果清單
            
        Returns:
            bool: 更新是否成功
        """
        return self.db_manager.update_article_status(results)
    
    def get_filter_statistics(self) -> Dict:
        """
        獲取篩選統計資料
        
        Returns:
            Dict: 包含各種統計資料
        """
        return self.db_manager.get_filter_statistics()
