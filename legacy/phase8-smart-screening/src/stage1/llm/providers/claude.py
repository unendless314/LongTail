#!/usr/bin/env python3
"""
Claude 客戶端

提供 Anthropic Claude 系列模型的整合。
"""

import time
import json
import logging
from typing import Dict, List

from ..base import BaseLLMClient

logger = logging.getLogger(__name__)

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
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 1.0) -> str:
        """使用 Claude API 完成"""
        start_time = time.time()
        
        try:
            import anthropic
            
            client = anthropic.Anthropic(api_key=self.api_key)
            
            response = client.messages.create(
                model=self.model_name,
                max_completion_tokens=max_tokens,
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
    
    def batch_complete(self, articles: List[Dict], system_prompt: str, max_tokens: int = 2000, temperature: float = 1.0) -> List[Dict]:
        """使用 Claude API 批量分析"""
        start_time = time.time()
        
        try:
            import anthropic
            
            client = anthropic.Anthropic(api_key=self.api_key)
            
            # 构建批量prompt - 强化版本确保数据一致性
            expected_ids = [article['id'] for article in articles]
            batch_prompt = f"""{system_prompt}

⚠️  重要：请分析以下 {len(articles)} 篇文章，必须为每篇文章返回结果，ID不能遗漏、重复或错误。

文章批次：
"""
            for article in articles:
                title = article.get('title', '')
                lead = article.get('lead', '')[:200]
                batch_prompt += f"""
[ID:{article['id']}] - 必须处理
標題：{title}
摘要：{lead}
---"""

            batch_prompt += f"""

🔺 必须返回JSON格式，包含全部 {len(articles)} 个ID：
{{
  "results": [
    {{"id": {expected_ids[0]}, "result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}},
    ...
    {{"id": {expected_ids[-1]}, "result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}}
  ]
}}

预期ID清单：{expected_ids}
确保results数组长度 = {len(articles)}，每个ID出现且仅出现一次。"""
            
            response = client.messages.create(
                model=self.model_name,
                max_completion_tokens=max_tokens,
                temperature=temperature,
                messages=[
                    {"role": "user", "content": batch_prompt}
                ]
            )
            
            # 解析批量响应
            content = response.content[0].text.strip()
            
            # 清理和解析JSON
            if content.startswith('```json'):
                content = content[7:-3]
            elif content.startswith('```'):
                content = content[3:-3]
                
            try:
                parsed_response = json.loads(content)
                results = parsed_response.get('results', [])
                
                # 严格验证批量处理结果
                final_results = self._validate_batch_results(articles, results, "Claude")
                
                # 更新统计
                usage = response.usage
                cost = self.estimate_cost(usage.input_tokens, usage.output_tokens)
                response_time = time.time() - start_time
                
                self.usage.add_request(usage.input_tokens, usage.output_tokens, cost, response_time)
                
                return final_results
                
            except json.JSONDecodeError as e:
                logger.error(f"Claude批量响应JSON解析失败: {e}")
                # 回退到逐一处理
                return super().batch_complete(articles, system_prompt, max_tokens, temperature)
            
        except Exception as e:
            response_time = time.time() - start_time
            self.usage.add_request(0, 0, 0, response_time, is_error=True)
            logger.error(f"Claude批量请求失败，回退到逐一处理: {e}")
            return super().batch_complete(articles, system_prompt, max_tokens, temperature)
    
    def estimate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """估算 Claude API 成本"""
        if self.model_name in self.pricing:
            prices = self.pricing[self.model_name]
            return (prompt_tokens * prices['input'] + completion_tokens * prices['output']) / 1_000_000
        else:
            # 預設使用 Haiku 價格
            return (prompt_tokens * 0.25 + completion_tokens * 1.25) / 1_000_000