#!/usr/bin/env python3
"""
LLM 客戶端基底類別和共用邏輯

提供統一的 LLM 介面、使用統計和結果驗證機制。
"""

import time
import json
import logging
from typing import Dict, List, Optional, Any
from abc import ABC, abstractmethod
from dataclasses import dataclass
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
                # 构建单篇文章的prompt - 清理HTML並控制長度
                title = article.get('title', '')
                lead = article.get('lead', '')
                
                # 清理HTML內容
                lead = self._clean_html_for_fallback(lead)
                if len(lead) > 200:
                    lead = lead[:200] + "..."
                if not lead.strip():
                    lead = "（無摘要內容）"
                
                single_prompt = f"""{system_prompt}

文章資訊：
標題：{title}
摘要：{lead}

請分析以上文章並返回JSON格式結果：
{{"result": "relevant|irrelevant|uncertain", "confidence": "high|medium|low"}}"""
                response = self.complete(single_prompt, max_tokens, temperature)
                
                # 简单解析 (需要子类重写以支持真正的批量处理)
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
    
    def _clean_html_for_fallback(self, content: str) -> str:
        """
        Fallback 專用的 HTML 清理方法
        移除 HTML 標籤並保留純文字
        """
        import re
        
        if not content:
            return ""
        
        # 移除 HTML 標籤
        content = re.sub(r'<[^>]+>', '', content)
        
        # 解碼 HTML 實體
        try:
            import html
            content = html.unescape(content)
        except:
            pass
        
        # 清理多餘的空白字符
        content = ' '.join(content.split())
        
        return content.strip()
    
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