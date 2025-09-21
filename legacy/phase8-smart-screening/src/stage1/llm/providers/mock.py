#!/usr/bin/env python3
"""
模擬 LLM 客戶端

提供測試和開發環境使用的模擬 LLM 服務。
"""

import time
import json
import logging
from typing import Dict, List

from ..base import BaseLLMClient

logger = logging.getLogger(__name__)

class MockLLMClient(BaseLLMClient):
    """模擬 LLM 客戶端 - 用於測試和開發"""
    
    def __init__(self, model_name: str = "mock-llm-v1"):
        super().__init__(model_name)
        self.responses = {
            'relevant_keywords': ['launch', 'ido', 'ico', 'token', 'project', 'release', 'debut', 'unveil'],
            'irrelevant_keywords': ['market', 'analysis', 'price', 'technical', 'education', 'tutorial'],
            'uncertain_keywords': ['crypto', 'blockchain', 'defi', 'web3']
        }
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 1.0) -> str:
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
            elif irrelevant_score > relevant_score and irrelevant_score > 0:
                result = "irrelevant"  
                confidence = "medium" if irrelevant_score >= 2 else "low"
            else:
                result = "uncertain"
                confidence = "low"
            
            response = json.dumps({
                "result": result,
                "confidence": confidence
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
    
    def batch_complete(self, articles: List[Dict], system_prompt: str, max_tokens: int = 2000, temperature: float = 1.0) -> List[Dict]:
        """批量文章分析 - 真正的批量处理"""
        start_time = time.time()
        
        try:
            # 模擬更短的網路延遲 (批量请求的优势)
            time.sleep(0.05)
            
            results = []
            total_prompt = system_prompt + "\n\n批量分析以下文章:\n"
            
            for article in articles:
                title = article.get('title', '')
                lead = article.get('lead', '')
                prompt_lower = f"{title} {lead}".lower()
                
                # 使用相同的关键字匹配逻辑
                relevant_score = sum(1 for keyword in self.responses['relevant_keywords'] 
                                    if keyword in prompt_lower)
                irrelevant_score = sum(1 for keyword in self.responses['irrelevant_keywords'] 
                                     if keyword in prompt_lower)
                
                if relevant_score > irrelevant_score and relevant_score > 0:
                    result = "relevant"
                    confidence = "high" if relevant_score >= 2 else "medium"
                elif irrelevant_score > relevant_score and irrelevant_score > 0:
                    result = "irrelevant"
                    confidence = "medium" if irrelevant_score >= 2 else "low"
                else:
                    result = "uncertain"
                    confidence = "low"
                
                results.append({
                    'article_id': article['id'],
                    'result': result,
                    'confidence': confidence
                })
                
                total_prompt += f"[ID:{article['id']}] {title}\n"
            
            # 更新统计 - 批量请求只计算一次网络开销
            prompt_tokens = len(total_prompt) // 4
            completion_tokens = len(json.dumps(results)) // 4
            cost = self.estimate_cost(prompt_tokens, completion_tokens)
            response_time = time.time() - start_time
            
            self.usage.add_request(prompt_tokens, completion_tokens, cost, response_time)
            
            return results
            
        except Exception as e:
            response_time = time.time() - start_time
            self.usage.add_request(0, 0, 0, response_time, is_error=True)
            # 如果批量处理失败，回退到逐一处理
            logger.warning(f"批量处理失败，回退到逐一处理: {e}")
            return super().batch_complete(articles, system_prompt, max_tokens, temperature)
    
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """模擬成本估算 ($0.001 per 1K tokens)"""
        return (prompt_tokens + completion_tokens) * 0.001 / 1000