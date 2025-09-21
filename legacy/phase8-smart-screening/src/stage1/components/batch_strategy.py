#!/usr/bin/env python3
"""
批量處理策略

負責管理 Stage1 篩選的批量處理邏輯，包括：
- 批量模式決策邏輯
- 批量處理執行
- 序列處理執行
- 處理模式選擇

從 Stage1Filter 提取出的批量處理策略邏輯。
"""

import logging
from typing import Dict, List, Any
from datetime import datetime

logger = logging.getLogger(__name__)


class BatchProcessingStrategy:
    """批量處理策略"""
    
    def __init__(self, llm_adapter, system_prompt: str, *, max_tokens: int = 200, temperature: float = 1.0):
        """
        初始化批量處理策略
        
        Args:
            llm_adapter: LLM 通訊適配器
            system_prompt: 系統提示詞
        """
        self.llm_adapter = llm_adapter
        self.system_prompt = system_prompt
        self.max_tokens = max_tokens
        self.temperature = temperature
    
    def should_use_batch_mode(self, articles_batch: List[Dict], user_preference: bool = True) -> bool:
        """
        決定是否使用批量模式
        
        考慮因素：
        1. 用戶偏好
        2. 批次大小 (太小沒必要批量)
        3. LLM客戶端是否支持批量處理
        4. Token限制估算
        
        Args:
            articles_batch: 文章批次
            user_preference: 用戶是否偏好批量模式
            
        Returns:
            bool: 是否應使用批量模式
        """
        # 用戶明確要求逐一處理
        if not user_preference:
            return False
        
        # 批次太小，逐一處理更好
        if len(articles_batch) < 3:
            logger.debug("批次過小，使用逐一處理模式")
            return False
        
        # 檢查LLM客戶端是否支持批量處理
        llm_client = self.llm_adapter.llm_client
        if not hasattr(llm_client, 'batch_complete'):
            logger.debug("LLM客戶端不支持批量處理，使用逐一處理模式")
            return False
        
        # 估算總token數，避免超出限制
        total_content = sum(
            len(article.get('title', '') or '') + len((article.get('lead', '') or '')[:200])
            for article in articles_batch
        )
        
        # 現代 LLM 都支援更大的 context，統一設定較高的限制
        if total_content > 50000:
            logger.debug(f"內容過多 ({total_content} 字符)，使用逐一處理避免token超限")
            return False
        
        logger.debug("條件滿足，使用批量推理模式")
        return True
    
    def process_batch_mode(self, articles_batch: List[Dict]) -> List[Dict]:
        """
        批量推理模式處理
        
        Args:
            articles_batch: 文章批次
            
        Returns:
            List[Dict]: 處理結果清單
        """
        try:
            logger.debug(f"使用批量推理處理 {len(articles_batch)} 篇文章")
            
            # 調用LLM客戶端的批量處理方法
            llm_client = self.llm_adapter.llm_client
            batch_results = llm_client.batch_complete(
                articles_batch, 
                self.system_prompt,
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            # 轉換為標準格式
            results = []
            for batch_result in batch_results:
                result = {
                    'article_id': batch_result['article_id'],
                    'stage1_result': batch_result['result'],
                    'stage1_confidence': batch_result['confidence'],
                    'processed_at': datetime.now()
                }
                results.append(result)
            
            logger.info(f"批量推理完成，成功 {len([r for r in results if r['stage1_result'] != 'error'])} 篇")
            return results
            
        except Exception as e:
            logger.error(f"批量推理失敗，回退到逐一處理: {e}")
            return self.process_sequential_mode(articles_batch)
    
    def process_sequential_mode(self, articles_batch: List[Dict]) -> List[Dict]:
        """
        逐一處理模式 (原有邏輯)
        
        Args:
            articles_batch: 文章批次
            
        Returns:
            List[Dict]: 處理結果清單
        """
        logger.debug(f"使用逐一處理模式處理 {len(articles_batch)} 篇文章")
        
        results = []
        llm_client = self.llm_adapter.llm_client
        
        for i, article in enumerate(articles_batch):
            try:
                # 建構篩選提示
                prompt = self.llm_adapter.build_filter_prompt(article)
                
                # LLM 分析
                logger.debug(f"處理文章 {article.get('id', 'unknown')} ({i+1}/{len(articles_batch)})")
                response = llm_client.complete(
                    f"{self.system_prompt}\n\n{prompt}",
                    max_tokens=self.max_tokens,
                    temperature=self.temperature
                )
                result = self.llm_adapter.parse_response(response)
                
                # 記錄結果
                filter_result = {
                    'article_id': article['id'],
                    'stage1_result': result['result'],
                    'stage1_confidence': result['confidence'],
                    'processed_at': datetime.now(),
                    'tokens_used': self.llm_adapter.estimate_tokens(prompt, response)
                }
                
                results.append(filter_result)
                logger.debug(f"文章 {article['id']} 結果: {result['result']} ({result['confidence']})")
                
            except Exception as e:
                logger.error(f"處理文章 {article.get('id', 'unknown')} 失敗: {e}")
                # 創建錯誤結果
                error_result = {
                    'article_id': article['id'],
                    'stage1_result': 'error',
                    'stage1_confidence': 'unknown',
                    'processed_at': datetime.now(),
                    'tokens_used': 0,
                    'error': str(e)
                }
                results.append(error_result)
        
        logger.info(f"逐一處理完成，成功 {len([r for r in results if r['stage1_result'] != 'error'])} 篇")
        return results
    
    def execute_filtering(self, articles_batch: List[Dict], use_batch_mode: bool = True) -> List[Dict]:
        """
        執行篩選處理 - 主要入口點
        
        Args:
            articles_batch: 文章批次
            use_batch_mode: 是否偏好使用批量模式
            
        Returns:
            List[Dict]: 處理結果清單
        """
        if not articles_batch:
            logger.warning("收到空的文章批次")
            return []
        
        logger.info(f"開始處理 {len(articles_batch)} 篇文章批次")
        
        # 決定處理模式
        should_batch = self.should_use_batch_mode(articles_batch, use_batch_mode)
        
        if should_batch:
            logger.info(f"開始處理 {len(articles_batch)} 篇文章批次 (模式: 批量推理)")
            return self.process_batch_mode(articles_batch)
        else:
            logger.info(f"開始處理 {len(articles_batch)} 篇文章批次 (模式: 逐一處理)")
            return self.process_sequential_mode(articles_batch)
    
    def get_processing_stats(self) -> Dict:
        """
        獲取處理策略統計資訊
        
        Returns:
            Dict: 統計資訊
        """
        return {
            'strategy_name': 'BatchProcessingStrategy',
            'supports_batch': True,
            'supports_sequential': True,
            'token_limit': 50000,
            'min_batch_size': 3
        }
