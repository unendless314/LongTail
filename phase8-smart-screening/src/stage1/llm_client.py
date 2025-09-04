#!/usr/bin/env python3
"""
LLM 客戶端模組

支援多種 LLM 服務的統一介面，包括提示詞優化和成本控制。

支援的 LLM 服務：
- OpenAI (GPT-3.5-turbo, GPT-4)
- Claude (Anthropic)
- 本地模組 (未來擴展)

設計原則：
- 統一介面
- 容錯處理  
- 成本追蹤
- 請求限速
"""

import time
import json
import logging
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime

logger = logging.getLogger(__name__)

@dataclass
class LLMUsage:
    """LLM 使用統計"""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0
    requests_count: int = 0
    error_count: int = 0
    avg_response_time: float = 0.0
    
    def add_request(self, prompt_tokens: int, completion_tokens: int, 
                   cost: float, response_time: float, is_error: bool = False):
        """添加單次請求統計"""
        if is_error:
            self.error_count += 1
        else:
            self.prompt_tokens += prompt_tokens
            self.completion_tokens += completion_tokens
            self.total_tokens += (prompt_tokens + completion_tokens)
            self.cost_usd += cost
        
        self.requests_count += 1
        
        # 更新平均響應時間
        if self.requests_count > 1:
            self.avg_response_time = (self.avg_response_time * (self.requests_count - 1) + response_time) / self.requests_count
        else:
            self.avg_response_time = response_time

class BaseLLMClient(ABC):
    """LLM 客戶端基底類別"""
    
    def __init__(self, model_name: str = ""):
        self.model_name = model_name
        self.usage = LLMUsage()
    
    @abstractmethod
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 0.1) -> str:
        """完成文字生成"""
        pass
    
    @abstractmethod
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """估算請求成本"""
        pass
    
    def get_usage_stats(self) -> Dict:
        """獲取使用統計"""
        return {
            'model': self.model_name,
            'requests': self.usage.requests_count,
            'total_tokens': self.usage.total_tokens,
            'prompt_tokens': self.usage.prompt_tokens,
            'completion_tokens': self.usage.completion_tokens,
            'cost_usd': round(self.usage.cost_usd, 4),
            'error_rate': self.usage.error_count / max(self.usage.requests_count, 1),
            'avg_response_time': round(self.usage.avg_response_time, 2)
        }

class MockLLMClient(BaseLLMClient):
    """模擬 LLM 客戶端 - 用於測試和開發"""
    
    def __init__(self, model_name: str = "mock-llm-v1"):
        super().__init__(model_name)
        self.responses = {
            'relevant_keywords': ['launch', 'ido', 'ico', 'token', 'project', 'release', 'debut', 'unveil'],
            'irrelevant_keywords': ['market', 'analysis', 'price', 'technical', 'education', 'tutorial'],
            'uncertain_keywords': ['crypto', 'blockchain', 'defi', 'web3']
        }
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 0.1) -> str:
        """模擬 LLM 完成"""
        start_time = time.time()
        
        try:
            # 模擬網路延遲
            time.sleep(0.1)
            
            # 簡單的關鍵字匹配邏輯
            prompt_lower = prompt.lower()
            
            # 檢查相關關鍵字
            relevant_score = sum(1 for keyword in self.responses['relevant_keywords'] 
                                if keyword in prompt_lower)
            irrelevant_score = sum(1 for keyword in self.responses['irrelevant_keywords'] 
                                 if keyword in prompt_lower)
            
            # 決定結果
            if relevant_score > irrelevant_score and relevant_score > 0:
                result = "relevant"
                confidence = "high" if relevant_score >= 2 else "medium"
                reasoning = f"包含 {relevant_score} 個項目發布相關關鍵詞"
            elif irrelevant_score > relevant_score and irrelevant_score > 0:
                result = "irrelevant"  
                confidence = "medium" if irrelevant_score >= 2 else "low"
                reasoning = f"包含 {irrelevant_score} 個非項目發布關鍵詞"
            else:
                result = "uncertain"
                confidence = "low"
                reasoning = "缺乏明確的判斷依據"
            
            response = json.dumps({
                "result": result,
                "confidence": confidence,
                "reasoning": reasoning
            }, ensure_ascii=False)
            
            # 更新統計
            prompt_tokens = len(prompt) // 4  # 粗略估算
            completion_tokens = len(response) // 4
            cost = self.estimate_cost(prompt_tokens, completion_tokens)
            response_time = time.time() - start_time
            
            self.usage.add_request(prompt_tokens, completion_tokens, cost, response_time)
            
            return response
            
        except Exception as e:
            response_time = time.time() - start_time
            self.usage.add_request(0, 0, 0, response_time, is_error=True)
            raise e
    
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """模擬成本估算 ($0.001 per 1K tokens)"""
        return (prompt_tokens + completion_tokens) * 0.001 / 1000

class OpenAIClient(BaseLLMClient):
    """OpenAI 客戶端"""
    
    def __init__(self, api_key: str, model_name: str = "gpt-3.5-turbo"):
        super().__init__(model_name)
        self.api_key = api_key
        
        # 價格表 (per 1K tokens)
        self.pricing = {
            'gpt-3.5-turbo': {'input': 0.0015, 'output': 0.002},
            'gpt-4': {'input': 0.03, 'output': 0.06},
            'gpt-4-turbo': {'input': 0.01, 'output': 0.03}
        }
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 0.1) -> str:
        """使用 OpenAI API 完成"""
        start_time = time.time()
        
        try:
            import openai
            openai.api_key = self.api_key
            
            response = openai.ChatCompletion.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature
            )
            
            # 提取回應
            content = response.choices[0].message.content.strip()
            
            # 更新統計
            usage = response.usage
            cost = self.estimate_cost(usage.prompt_tokens, usage.completion_tokens)
            response_time = time.time() - start_time
            
            self.usage.add_request(usage.prompt_tokens, usage.completion_tokens, cost, response_time)
            
            return content
            
        except Exception as e:
            response_time = time.time() - start_time
            self.usage.add_request(0, 0, 0, response_time, is_error=True)
            logger.error(f"OpenAI API 請求失敗: {e}")
            raise e
    
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """估算 OpenAI API 成本"""
        if self.model_name in self.pricing:
            prices = self.pricing[self.model_name]
            return (prompt_tokens * prices['input'] + completion_tokens * prices['output']) / 1000
        else:
            # 預設使用 GPT-3.5-turbo 價格
            return (prompt_tokens * 0.0015 + completion_tokens * 0.002) / 1000

class ClaudeClient(BaseLLMClient):
    """Claude (Anthropic) 客戶端"""
    
    def __init__(self, api_key: str, model_name: str = "claude-3-haiku-20240307"):
        super().__init__(model_name)
        self.api_key = api_key
        
        # Claude 價格表 (per 1M tokens)  
        self.pricing = {
            'claude-3-haiku-20240307': {'input': 0.25, 'output': 1.25},
            'claude-3-sonnet-20240229': {'input': 3.0, 'output': 15.0},
            'claude-3-opus-20240229': {'input': 15.0, 'output': 75.0}
        }
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 0.1) -> str:
        """使用 Claude API 完成"""
        start_time = time.time()
        
        try:
            import anthropic
            
            client = anthropic.Anthropic(api_key=self.api_key)
            
            response = client.messages.create(
                model=self.model_name,
                max_tokens=max_tokens,
                temperature=temperature,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            # 提取回應
            content = response.content[0].text.strip()
            
            # 更新統計
            usage = response.usage
            cost = self.estimate_cost(usage.input_tokens, usage.output_tokens)
            response_time = time.time() - start_time
            
            self.usage.add_request(usage.input_tokens, usage.output_tokens, cost, response_time)
            
            return content
            
        except Exception as e:
            response_time = time.time() - start_time
            self.usage.add_request(0, 0, 0, response_time, is_error=True)
            logger.error(f"Claude API 請求失敗: {e}")
            raise e
    
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """估算 Claude API 成本"""
        if self.model_name in self.pricing:
            prices = self.pricing[self.model_name]
            return (prompt_tokens * prices['input'] + completion_tokens * prices['output']) / 1_000_000
        else:
            # 預設使用 Haiku 價格
            return (prompt_tokens * 0.25 + completion_tokens * 1.25) / 1_000_000

class RateLimitedLLMClient:
    """限速 LLM 客戶端包裝器"""
    
    def __init__(self, client: BaseLLMClient, requests_per_minute: int = 60):
        self.client = client
        self.requests_per_minute = requests_per_minute
        self.request_times = []
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 0.1) -> str:
        """帶限速的完成"""
        self._wait_for_rate_limit()
        return self.client.complete(prompt, max_tokens, temperature)
    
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
        client = OpenAIClient(api_key, model or "gpt-3.5-turbo")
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

def main():
    """測試 LLM 客戶端"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    print("🧪 測試 LLM 客戶端")
    print("=" * 50)
    
    # 測試模擬客戶端
    print("\\n1️⃣ 測試模擬客戶端")
    mock_client = create_llm_client('mock')
    
    test_prompts = [
        "New DeFi token launches with $10M IDO next week",
        "Bitcoin price analysis shows bullish momentum",
        "Cryptocurrency education for beginners"
    ]
    
    for i, prompt in enumerate(test_prompts):
        try:
            response = mock_client.complete(f"分析文章: {prompt}")
            print(f"   提示 {i+1}: {response[:50]}...")
        except Exception as e:
            print(f"   提示 {i+1} 失敗: {e}")
    
    # 顯示使用統計
    print("\\n2️⃣ 使用統計")
    stats = mock_client.get_usage_stats()
    for key, value in stats.items():
        print(f"   {key}: {value}")
    
    # 測試成本估算
    print("\\n3️⃣ 成本估算")
    cost = mock_client.estimate_cost(200, 50)  # 200 prompt + 50 completion tokens
    print(f"   200+50 tokens 成本: ${cost:.6f}")
    
    print("\\n✅ LLM 客戶端測試完成")

if __name__ == "__main__":
    main()