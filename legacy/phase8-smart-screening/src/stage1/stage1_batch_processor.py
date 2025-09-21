#!/usr/bin/env python3
"""
Stage 1 批次處理器

管理階段1篩選的批次處理流程，包括：
- 批次文章載入
- 批次篩選處理
- 進度追蹤
- 錯誤處理
- 統計報告

設計特點：
- 批次大小：50 篇/批次
- 容錯處理：單篇失敗不影響批次
- 進度追蹤：即時狀態更新
- 統計追蹤：處理效能和成本監控
"""

import sqlite3
from utils.db import connect_db
import time
from typing import Dict, List, Optional, Tuple
from datetime import datetime
import logging

try:
    from .stage1_filter import Stage1Filter
    from .llm_client import BaseLLMClient
except ImportError:
    from stage1_filter import Stage1Filter
    from llm_client import BaseLLMClient

logger = logging.getLogger(__name__)

class Stage1BatchProcessor:
    """階段1批次處理器"""
    
    def __init__(self, db_path: str, filter_instance: Stage1Filter, batch_size: int = 50):
        """
        初始化批次處理器
        
        Args:
            db_path: 資料庫路徑
            filter_instance: Stage1Filter 實例
            batch_size: 批次大小
        """
        self.db_path = db_path
        self.filter = filter_instance
        self.batch_size = batch_size
        
        if not self.db_path:
            raise ValueError("資料庫路徑不能為空")
        
        # 處理統計
        self.processing_stats = {
            'start_time': None,
            'end_time': None,
            'total_processed': 0,
            'successful_articles': 0,
            'error_articles': 0,
            'batches_processed': 0,
            'relevant_articles': 0,
            'irrelevant_articles': 0,
            'uncertain_articles': 0,
            'total_tokens_used': 0,
            'estimated_cost': 0.0
        }
    
    def get_pending_articles_count(self) -> int:
        """獲取待處理文章數量"""
        try:
            with connect_db(self.db_path) as conn:
                cursor = conn.execute("""
                    SELECT COUNT(*) FROM articles_index 
                    WHERE stage1_processed = 0 OR stage1_processed IS NULL
                """)
                return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"獲取待處理文章數量失敗: {e}")
            return 0
    
    def get_next_batch(self) -> List[Dict]:
        """
        獲取下一個待處理批次
        
        Returns:
            List[Dict]: 文章清單，包含 id, title, url, lead, published
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                cursor = conn.execute("""
                    SELECT id, title, url, lead, published 
                    FROM articles_index 
                    WHERE stage1_processed = 0 OR stage1_processed IS NULL
                    ORDER BY published DESC, id ASC
                    LIMIT ?
                """, (self.batch_size,))
                
                articles = []
                for row in cursor:
                    articles.append({
                        'id': row['id'],
                        'title': row['title'] or '',
                        'url': row['url'] or '',
                        'lead': row['lead'] or '',
                        'published': row['published']
                    })
                
                logger.debug(f"載入 {len(articles)} 篇文章進行批次處理")
                return articles
                
        except Exception as e:
            logger.error(f"載入批次文章失敗: {e}")
            return []
    
    def process_batch(self) -> Optional[Dict]:
        """
        處理一個批次
        
        Returns:
            Dict: 批次處理結果，包含統計資料
        """
        # 獲取待處理批次
        batch_articles = self.get_next_batch()
        if not batch_articles:
            logger.info("沒有待處理的文章")
            return {
                'status': 'no_pending_articles',
                'processed_count': 0,
                'successful_count': 0,
                'error_count': 0,
                'relevant_count': 0,
                'processing_time': 0.0
            }
        
        batch_start_time = time.time()
        logger.info(f"開始處理批次：{len(batch_articles)} 篇文章")
        
        try:
            # 篩選處理
            filter_results = self.filter.filter_articles(batch_articles)
            
            # 更新資料庫狀態
            update_success = self.filter.update_article_status(filter_results)
            
            # 統計結果
            batch_stats = self._calculate_batch_stats(filter_results, batch_start_time)
            
            # 更新總體統計
            self._update_processing_stats(batch_stats)
            
            logger.info(f"批次處理完成：{batch_stats['processed_count']} 篇，"
                       f"{batch_stats['relevant_count']} 篇相關")
            
            return batch_stats
            
        except Exception as e:
            logger.error(f"批次處理失敗: {e}")
            return {
                'status': 'error',
                'processed_count': 0,
                'successful_count': 0,
                'error_count': len(batch_articles),
                'relevant_count': 0,
                'processing_time': time.time() - batch_start_time,
                'error_message': str(e)
            }
    
    def _calculate_batch_stats(self, results: List[Dict], start_time: float) -> Dict:
        """計算批次統計資料"""
        processing_time = time.time() - start_time
        
        stats = {
            'status': 'success',
            'processed_count': len(results),
            'successful_count': len([r for r in results if r['stage1_result'] != 'error']),
            'error_count': len([r for r in results if r['stage1_result'] == 'error']),
            'relevant_count': len([r for r in results if r['stage1_result'] == 'relevant']),
            'irrelevant_count': len([r for r in results if r['stage1_result'] == 'irrelevant']),
            'uncertain_count': len([r for r in results if r['stage1_result'] == 'uncertain']),
            'processing_time': processing_time,
            'articles_per_second': len(results) / max(processing_time, 0.1),
            'total_tokens': sum(r.get('tokens_used', 0) for r in results),
            'avg_tokens_per_article': sum(r.get('tokens_used', 0) for r in results) / max(len(results), 1)
        }
        
        return stats
    
    def _update_processing_stats(self, batch_stats: Dict):
        """更新總體處理統計"""
        self.processing_stats['total_processed'] += batch_stats['processed_count']
        self.processing_stats['successful_articles'] += batch_stats['successful_count']
        self.processing_stats['error_articles'] += batch_stats['error_count']
        self.processing_stats['relevant_articles'] += batch_stats['relevant_count']
        self.processing_stats['irrelevant_articles'] += batch_stats['irrelevant_count']
        self.processing_stats['uncertain_articles'] += batch_stats['uncertain_count']
        self.processing_stats['batches_processed'] += 1
        self.processing_stats['total_tokens_used'] += batch_stats.get('total_tokens', 0)
        
        # 估算成本 (假設每1000 tokens約 $0.002)
        tokens_cost = batch_stats.get('total_tokens', 0) * 0.002 / 1000
        self.processing_stats['estimated_cost'] += tokens_cost
    
    def process_all_pending(self, max_batches: Optional[int] = None, 
                          progress_callback: Optional[callable] = None) -> Dict:
        """
        處理所有待處理文章
        
        Args:
            max_batches: 最大批次數限制
            progress_callback: 進度回調函數 callback(batch_num, total_pending, batch_stats)
            
        Returns:
            Dict: 完整處理統計
        """
        total_pending = self.get_pending_articles_count()
        if total_pending == 0:
            logger.info("沒有待處理的文章")
            return self.get_processing_summary()
        
        logger.info(f"開始處理 {total_pending} 篇待處理文章")
        self.processing_stats['start_time'] = datetime.now()
        
        batch_count = 0
        while True:
            # 檢查批次限制
            if max_batches and batch_count >= max_batches:
                logger.info(f"達到最大批次限制 ({max_batches})，停止處理")
                break
            
            # 處理批次
            batch_stats = self.process_batch()
            if not batch_stats or batch_stats['processed_count'] == 0:
                logger.info("所有文章處理完成")
                break
            
            batch_count += 1
            
            # 進度回調
            if progress_callback:
                remaining = self.get_pending_articles_count()
                progress_callback(batch_count, remaining, batch_stats)
        
        self.processing_stats['end_time'] = datetime.now()
        
        final_summary = self.get_processing_summary()
        logger.info(f"處理完成：{final_summary['total_processed']} 篇文章，"
                   f"{final_summary['relevant_articles']} 篇相關")
        
        return final_summary
    
    def get_processing_summary(self) -> Dict:
        """獲取處理摘要統計"""
        stats = self.processing_stats.copy()
        
        if stats['total_processed'] > 0:
            stats['success_rate'] = stats['successful_articles'] / stats['total_processed']
            stats['relevant_rate'] = stats['relevant_articles'] / stats['total_processed']
            stats['error_rate'] = stats['error_articles'] / stats['total_processed']
            stats['avg_tokens_per_article'] = stats['total_tokens_used'] / stats['total_processed']
        else:
            stats.update({
                'success_rate': 0.0,
                'relevant_rate': 0.0, 
                'error_rate': 0.0,
                'avg_tokens_per_article': 0.0
            })
        
        # 計算處理時間
        if stats['start_time'] and stats['end_time']:
            duration = (stats['end_time'] - stats['start_time']).total_seconds()
            stats['total_duration_seconds'] = duration
            stats['articles_per_second'] = stats['total_processed'] / max(duration, 1)
        else:
            stats['total_duration_seconds'] = 0
            stats['articles_per_second'] = 0
        
        return stats
    
    def get_stage1_candidates(self) -> List[Dict]:
        """
        獲取階段1篩選出的相關文章 (階段2候選)
        
        Returns:
            List[Dict]: 相關文章清單
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                cursor = conn.execute("""
                    SELECT id, title, url, published, stage1_confidence
                    FROM articles_index 
                    WHERE stage1_result = 'relevant'
                    ORDER BY 
                        CASE stage1_confidence 
                            WHEN 'high' THEN 1 
                            WHEN 'medium' THEN 2 
                            ELSE 3 
                        END,
                        published DESC
                """)
                
                candidates = []
                for row in cursor:
                    candidates.append({
                        'id': row['id'],
                        'title': row['title'],
                        'url': row['url'],
                        'published': row['published'],
                        'confidence': row['stage1_confidence']
                    })
                
                logger.info(f"獲取 {len(candidates)} 篇階段2候選文章")
                return candidates
                
        except Exception as e:
            logger.error(f"獲取階段2候選文章失敗: {e}")
            return []


def main():
    """測試 Stage1BatchProcessor"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    # 建立測試環境
    from llm_client import create_llm_client
    from stage1_filter import Stage1Filter
    
    print("🧪 測試 Stage1BatchProcessor")
    print("=" * 60)
    
    try:
        # 初始化組件
        llm_client = create_llm_client('mock')
        stage1_filter = Stage1Filter(llm_client, "data/index.db")
        processor = Stage1BatchProcessor("data/index.db", stage1_filter, batch_size=5)
        
        # 測試獲取待處理數量
        print("\\n1️⃣ 測試待處理文章查詢")
        pending_count = processor.get_pending_articles_count()
        print(f"   待處理文章: {pending_count} 篇")
        
        if pending_count == 0:
            print("   沒有待處理文章，跳過批次處理測試")
        else:
            # 測試獲取批次
            print("\\n2️⃣ 測試批次載入")
            batch = processor.get_next_batch()
            print(f"   載入批次: {len(batch)} 篇文章")
            
            if batch:
                for i, article in enumerate(batch[:3]):  # 只顯示前3篇
                    print(f"   文章 {i+1}: {article['title'][:50]}...")
        
        # 測試統計功能
        print("\\n3️⃣ 測試統計功能")
        summary = processor.get_processing_summary()
        print(f"   已處理: {summary['total_processed']} 篇")
        print(f"   成功率: {summary['success_rate']:.1%}")
        print(f"   相關文章: {summary['relevant_articles']} 篇")
        
        # 測試候選文章查詢
        print("\\n4️⃣ 測試階段2候選查詢")
        candidates = processor.get_stage1_candidates()
        print(f"   階段2候選: {len(candidates)} 篇")
        
        print("\\n✅ Stage1BatchProcessor 測試完成")
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
