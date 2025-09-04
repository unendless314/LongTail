#!/usr/bin/env python3
"""
LLM 客戶端模組

支援多種 LLM 服務的統一介面，包括提示詞優化和成本控制。

支援的 LLM 服務：
- OpenAI (GPT-5-mini, GPT-4o-mini)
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
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 1.0) -> str:
        """完成文字生成"""
        pass
    
    def batch_complete(self, articles: List[Dict], system_prompt: str, max_tokens: int = 2000, temperature: float = 1.0) -> List[Dict]:
        """批量文章分析 - 默认实现为逐一处理的fallback"""
        results = []
        for article in articles:
            try:
                # 构建单篇文章的prompt
                single_prompt = f"{system_prompt}\n\n文章資訊：\n標題：{article.get('title', '')}\n摘要：{article.get('lead', '')}"
                response = self.complete(single_prompt, max_tokens//len(articles), temperature)
                
                # 简单解析 (需要子类重写以支持真正的批量处理)
                import json
                try:
                    result = json.loads(response.strip())
                    result['article_id'] = article['id']
                    results.append(result)
                except:
                    results.append({
                        'article_id': article['id'],
                        'result': 'uncertain',
                        'confidence': 'low'
                    })
            except Exception as e:
                results.append({
                    'article_id': article['id'],
                    'result': 'error',
                    'confidence': 'unknown'
                })
        return results
    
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
    
    def _validate_batch_results(self, input_articles: List[Dict], ai_results: List[Dict], model_name: str = "") -> List[Dict]:
        """
        严格验证批量处理结果的数据一致性
        
        验证项目：
        1. 结果数量 = 输入数量
        2. ID完整性 (无遗漏、无重复、无非法值)
        3. 结果格式完整性
        4. 顺序一致性保证
        
        Args:
            input_articles: 输入的文章列表
            ai_results: AI返回的结果列表
            model_name: 模型名称 (用于日志)
            
        Returns:
            List[Dict]: 验证后的标准格式结果列表
        """
        expected_ids = {article['id'] for article in input_articles}
        expected_count = len(input_articles)
        
        logger.info(f"[{model_name}] 验证批量结果: 期望 {expected_count} 篇，收到 {len(ai_results)} 篇")
        
        # 1. 基础验证：结果数量检查
        if len(ai_results) != expected_count:
            logger.warning(f"[{model_name}] 结果数量不匹配: 期望 {expected_count}，实际 {len(ai_results)}")
        
        # 2. ID验证：提取和检查所有ID
        received_ids = []
        valid_results = {}
        
        for result in ai_results:
            result_id = result.get('id')
            
            # 检查ID存在性
            if result_id is None:
                logger.error(f"[{model_name}] 发现缺少ID的结果: {result}")
                continue
            
            # 检查ID合法性
            if result_id not in expected_ids:
                logger.error(f"[{model_name}] 发现非法ID: {result_id}，期望ID: {expected_ids}")
                continue
            
            # 检查ID重复
            if result_id in received_ids:
                logger.error(f"[{model_name}] 发现重复ID: {result_id}")
                continue
            
            received_ids.append(result_id)
            valid_results[result_id] = result
        
        # 3. 完整性检查：找出遗漏的ID
        received_id_set = set(received_ids)
        missing_ids = expected_ids - received_id_set
        extra_ids = received_id_set - expected_ids
        
        if missing_ids:
            logger.error(f"[{model_name}] 遗漏ID: {missing_ids}")
        
        if extra_ids:
            logger.error(f"[{model_name}] 多余ID: {extra_ids}")
        
        # 4. 构建最终结果：确保顺序一致性
        final_results = []
        success_count = 0
        fallback_count = 0
        
        for article in input_articles:
            article_id = article['id']
            
            if article_id in valid_results:
                # 使用AI的分析结果
                ai_result = valid_results[article_id]
                
                # 验证结果格式完整性
                final_result = {
                    'article_id': article_id,
                    'result': ai_result.get('result', 'uncertain'),
                    'confidence': ai_result.get('confidence', 'low')
                }
                
                # 验证枚举值
                if final_result['result'] not in ['relevant', 'irrelevant', 'uncertain']:
                    logger.warning(f"[{model_name}] ID {article_id} 结果值异常: {final_result['result']}")
                    final_result['result'] = 'uncertain'
                
                if final_result['confidence'] not in ['high', 'medium', 'low']:
                    logger.warning(f"[{model_name}] ID {article_id} 信心度异常: {final_result['confidence']}")
                    final_result['confidence'] = 'low'
                
                success_count += 1
                
            else:
                # 使用fallback结果
                final_result = {
                    'article_id': article_id,
                    'result': 'uncertain',
                    'confidence': 'low'
                }
                fallback_count += 1
            
            final_results.append(final_result)
        
        # 5. 质量报告
        success_rate = success_count / expected_count
        logger.info(f"[{model_name}] 批量验证完成: {success_count}/{expected_count} 成功 ({success_rate:.1%})")
        
        if fallback_count > 0:
            logger.warning(f"[{model_name}] {fallback_count} 篇文章使用fallback结果")
        
        # 质量阈值检查：如果成功率过低，考虑降级到逐一处理
        if success_rate < 0.8:  # 80%成功率阈值
            logger.error(f"[{model_name}] 批量处理质量过低 ({success_rate:.1%})，建议降级到逐一处理")
        
        return final_results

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

class OpenAIClient(BaseLLMClient):
    """OpenAI 客戶端"""
    
    def __init__(self, api_key: str, model_name: str = "gpt-3.5-turbo"):
        super().__init__(model_name)
        self.api_key = api_key
        
        # 價格表 (per 1K tokens) - 2024年最新價格
        self.pricing = {
            'gpt-3.5-turbo': {'input': 0.0005, 'output': 0.0015},
            'gpt-4': {'input': 0.03, 'output': 0.06},
            'gpt-4-turbo': {'input': 0.01, 'output': 0.03},
            'gpt-4o-mini': {'input': 0.00015, 'output': 0.0006},
            'gpt-4o': {'input': 0.0025, 'output': 0.01}
        }
    
    def complete(self, prompt: str, max_tokens: int = 150, temperature: float = 1.0) -> str:
        """使用 OpenAI API 完成"""
        start_time = time.time()
        
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=self.api_key)
            
            response = client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_completion_tokens=max_tokens,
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
    
    def batch_complete(self, articles: List[Dict], system_prompt: str, max_tokens: int = 2000, temperature: float = 1.0) -> List[Dict]:
        """使用 OpenAI API 批量分析"""
        start_time = time.time()
        
        try:
            from openai import OpenAI
            
            client = OpenAI(api_key=self.api_key)
            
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
            
            response = client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": batch_prompt}
                ],
                max_completion_tokens=max_tokens,
                temperature=temperature
            )
            
            # 解析批量响应
            content = response.choices[0].message.content.strip()
            
            # 清理和解析JSON
            if content.startswith('```json'):
                content = content[7:-3]
            elif content.startswith('```'):
                content = content[3:-3]
                
            try:
                parsed_response = json.loads(content)
                results = parsed_response.get('results', [])
                
                # 严格验证批量处理结果
                final_results = self._validate_batch_results(articles, results, "OpenAI")
                
                # 更新统计
                usage = response.usage
                cost = self.estimate_cost(usage.prompt_tokens, usage.completion_tokens)
                response_time = time.time() - start_time
                
                self.usage.add_request(usage.prompt_tokens, usage.completion_tokens, cost, response_time)
                
                return final_results
                
            except json.JSONDecodeError as e:
                logger.error(f"OpenAI批量响应JSON解析失败: {e}")
                # 回退到逐一处理
                return super().batch_complete(articles, system_prompt, max_tokens, temperature)
            
        except Exception as e:
            response_time = time.time() - start_time
            self.usage.add_request(0, 0, 0, response_time, is_error=True)
            logger.error(f"OpenAI批量请求失败，回退到逐一处理: {e}")
            return super().batch_complete(articles, system_prompt, max_tokens, temperature)
    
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