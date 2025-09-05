#!/usr/bin/env python3
"""
LLM 通訊適配器

負責處理與 LLM 的所有通訊邏輯，包括：
- 建構篩選提示詞
- 解析 LLM 回應
- Token 數量估算

從 Stage1Filter 提取出的 LLM 通訊邏輯。
"""

import json
import logging
import urllib.parse
from typing import Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class FilterLLMAdapter:
    """LLM 通訊適配器"""
    
    def __init__(self, llm_client: Any):
        """
        初始化 LLM 適配器
        
        Args:
            llm_client: LLM 客戶端實例
        """
        self.llm_client = llm_client
    
    def build_filter_prompt(self, article: Dict) -> str:
        """
        建構單篇文章的篩選提示詞
        
        Args:
            article: 文章資訊字典，包含 title, url, lead, published 等字段
            
        Returns:
            str: 完整的提示詞
        """
        # 提取文章基本資訊
        title = article.get('title', '').strip()
        url = article.get('url', '')
        lead = (article.get('lead', '') or '').strip()[:500]  # 限制摘要長度
        published = article.get('published', '')
        
        # 從 URL 提取網站名稱
        website = self._extract_website_name(url)
        
        # 格式化發布時間
        formatted_time = self._format_published_time(published)
        
        # 建構提示詞
        prompt = f"""文章資訊：
標題：{title}
網站：{website}
時間：{formatted_time}
摘要：{lead}"""
        
        return prompt
    
    def parse_response(self, response: str) -> Dict:
        """
        解析 LLM 的 JSON 回應
        
        Args:
            response: LLM 原始回應字符串
            
        Returns:
            Dict: 包含 result, confidence 等字段的解析結果
        """
        try:
            # 嘗試解析 JSON
            parsed = json.loads(response.strip())
            
            # 驗證必要字段
            result = parsed.get('result', '').lower()
            confidence = parsed.get('confidence', '').lower()
            
            # 驗證結果值
            if result not in ['relevant', 'irrelevant', 'uncertain']:
                logger.warning(f"無效的 result 值: {result}")
                result = 'uncertain'
            
            if confidence not in ['high', 'medium', 'low']:
                logger.warning(f"無效的 confidence 值: {confidence}")
                confidence = 'low'
            
            return {
                'result': result,
                'confidence': confidence,
                'raw_response': response
            }
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON 解析錯誤: {e}, 原始回應: {response}")
            return {
                'result': 'uncertain',
                'confidence': 'low',
                'raw_response': response
            }
        except Exception as e:
            logger.error(f"回應解析異常: {e}, 原始回應: {response}")
            return {
                'result': 'uncertain',
                'confidence': 'low',
                'raw_response': response
            }
    
    def estimate_tokens(self, prompt: str, response: str) -> int:
        """
        粗略估算 token 使用量
        
        Args:
            prompt: 輸入提示詞
            response: LLM 回應
            
        Returns:
            int: 估算的 token 數量
        """
        # 簡單的 token 估算：1 token ≈ 4 個字符
        total_chars = len(prompt) + len(response)
        estimated_tokens = total_chars // 4
        
        return max(estimated_tokens, 1)  # 至少 1 個 token
    
    def _extract_website_name(self, url: str) -> str:
        """
        從 URL 提取網站名稱
        
        Args:
            url: 文章 URL
            
        Returns:
            str: 網站名稱
        """
        if not url:
            return "unknown"
        
        try:
            parsed = urllib.parse.urlparse(url)
            domain = parsed.netloc.lower()
            
            # 移除 www. 前綴
            if domain.startswith('www.'):
                domain = domain[4:]
            
            return domain
        except Exception:
            return "unknown"
    
    def _format_published_time(self, published: str) -> str:
        """
        格式化發布時間
        
        Args:
            published: 原始發布時間字符串
            
        Returns:
            str: 格式化後的時間字符串
        """
        if not published:
            return "unknown"
        
        try:
            # 嘗試解析常見的時間格式
            if isinstance(published, str):
                # 如果已經是 YYYY-MM-DD 格式，直接返回
                if len(published) >= 10 and published[4] == '-' and published[7] == '-':
                    return published[:10]
                
                # 嘗試解析其他格式
                from datetime import datetime
                dt = datetime.fromisoformat(published.replace('Z', '+00:00'))
                return dt.strftime('%Y-%m-%d')
        except Exception:
            pass
        
        return str(published)[:10] if len(str(published)) >= 10 else str(published)