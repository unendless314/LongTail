#!/usr/bin/env python3
"""
限速 LLM 客戶端包裝器

提供 API 請求限速功能，防止超出服務商的速率限制。
"""

import time
import logging
from typing import Dict, List

from .base import BaseLLMClient

logger = logging.getLogger(__name__)

class RateLimitedLLMClient:
    """限速 LLM 客戶端包裝器"""
    
    def __init__(self, client: BaseLLMClient, requests_per_minute: int = 60):
        self.client = client
        self.requests_per_minute = requests_per_minute
        self.request_times = []
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 1.0) -> str:
        """帶限速的完成"""
        self._wait_for_rate_limit()
        return self.client.complete(prompt, max_tokens, temperature)
    
    def batch_complete(self, articles: List[Dict], system_prompt: str, max_tokens: int = 2000, temperature: float = 1.0) -> List[Dict]:
        """帶限速的批量完成"""
        self._wait_for_rate_limit()
        return self.client.batch_complete(articles, system_prompt, max_tokens, temperature)
    
    def _wait_for_rate_limit(self):
        """等待直到可以發送請求"""
        now = time.time()
        
        # 清理超過 1 分鐘的記錄
        self.request_times = [t for t in self.request_times if now - t < 60]
        
        # 如果達到限制，等待
        if len(self.request_times) >= self.requests_per_minute:
            sleep_time = 60 - (now - self.request_times[0]) + 0.1
            logger.info(f"達到速率限制，等待 {sleep_time:.1f} 秒")
            time.sleep(sleep_time)
            self.request_times = self.request_times[1:]
        
        # 記錄當前請求時間
        self.request_times.append(now)
    
    def get_usage_stats(self) -> Dict:
        """獲取使用統計"""
        return self.client.get_usage_stats()
    
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """估算成本"""
        return self.client.estimate_cost(prompt_tokens, completion_tokens)