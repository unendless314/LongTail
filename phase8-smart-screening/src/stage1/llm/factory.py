#!/usr/bin/env python3
"""
LLM 客戶端工廠函數

提供統一的 LLM 客戶端建立介面。
"""

from .base import BaseLLMClient
from .rate_limiter import RateLimitedLLMClient
from .providers.mock import MockLLMClient
from .providers.openai import OpenAIClient
from .providers.claude import ClaudeClient

def create_llm_client(provider: str, api_key: str = "", model: str = "", 
                     rate_limit: int = 60) -> BaseLLMClient:
    """
    建立 LLM 客戶端
    
    Args:
        provider: 'openai', 'claude', 'mock'
        api_key: API 金鑰
        model: 模型名稱
        rate_limit: 每分鐘請求限制
        
    Returns:
        BaseLLMClient: LLM 客戶端實例
    """
    if provider.lower() == 'mock':
        client = MockLLMClient(model or "mock-llm-v1")
    elif provider.lower() == 'openai':
        if not api_key:
            raise ValueError("OpenAI 需要 API 金鑰")
        client = OpenAIClient(api_key, model or "gpt-4o-mini")
    elif provider.lower() == 'claude':
        if not api_key:
            raise ValueError("Claude 需要 API 金鑰")
        client = ClaudeClient(api_key, model or "claude-3-haiku-20240307")
    else:
        raise ValueError(f"不支援的 LLM 提供商: {provider}")
    
    # 包裝限速器
    if rate_limit > 0:
        client = RateLimitedLLMClient(client, rate_limit)
    
    return client