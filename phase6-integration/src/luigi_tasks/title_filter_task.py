"""
Step 1: 標題篩選任務

Luigi 任務實作 - 批量分析文章標題，篩選出可能包含項目資訊的候選文章。
支援檢查點恢復和批量處理優化。
"""

import luigi
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from .base_task import Phase6Task
from core.data_source import DataSourceFactory, DataSourceConfig
from core.batch_processor import BatchProcessor, BatchProcessorConfig, ProcessingMode
from core.models import Article
from ai.factory import create_title_analyzer

logger = logging.getLogger(__name__)


class TitleFilterTask(Phase6Task):
    """Step 1: 標題篩選任務"""
    
    # 任務特定參數
    threshold = luigi.FloatParameter(default=7.0)
    batch_size = luigi.OptionalIntParameter(default=None)
    
    def output(self):
        """定義任務輸出"""
        output_path = self.get_unique_output_path(suffix=".json")
        return luigi.LocalTarget(str(output_path))
    
    def run_task(self) -> Dict[str, Any]:
        """執行標題篩選任務"""
        logger.info(f"🧠 開始 Step 1: 標題篩選任務")
        logger.info(f"  輸入檔案: {self.input_file}")
        logger.info(f"  篩選門檻: {self.threshold}")
        logger.info(f"  處理模式: {self.processing_mode}")
        
        # 創建資料來源
        data_config = DataSourceConfig(batch_size=1000, strict_validation=False)
        data_source = DataSourceFactory.create_data_source(str(self.input_file), data_config)
        
        # 創建批量處理器
        batch_config = BatchProcessorConfig(
            processing_mode=ProcessingMode(self.processing_mode),
            base_batch_size=self.batch_size or self._get_default_batch_size()
        )
        processor = BatchProcessor(batch_config)
        
        # 創建 AI 分析器
        title_analyzer = create_title_analyzer(
            mock_mode=self.dry_run,
            batch_size=batch_config.base_batch_size,
            max_retries=3,
            timeout_seconds=60
        )
        
        # 流式批量處理
        relevant_articles = []
        processed_batches = 0
        total_articles = 0
        checkpoint_interval = 10  # 每 10 批次保存檢查點
        
        logger.info(f"🔄 開始流式批量處理...")
        
        for batch in processor.create_batches_from_data_source(data_source):
            processed_batches += 1
            total_articles += len(batch.articles)
            
            # 預算檢查
            estimated_cost = len(batch.articles) * 75 * self.cost_tracker.model_tier.input_price_per_1k / 1000
            if not self.cost_tracker.check_budget_before_call(estimated_cost):
                logger.error("⛔ 預算不足，停止處理")
                break
            
            # AI 標題分析
            batch_results = self._analyze_batch(batch.articles, title_analyzer, batch.id)
            relevant_articles.extend(batch_results)
            
            # 進度報告
            if processed_batches % 5 == 0:
                logger.info(f"📊 已處理 {processed_batches} 批次，篩選出 {len(relevant_articles)} 篇相關文章")
            
            # 檢查點保存
            if processed_batches % checkpoint_interval == 0:
                self._save_progress_checkpoint(relevant_articles, processed_batches, total_articles)
        
        # 收集結果
        data_stats = data_source.get_stats()
        
        result = {
            'input_file': str(self.input_file),
            'total_articles_processed': total_articles,
            'relevant_articles_count': len(relevant_articles),
            'relevant_articles': [self._article_to_dict(article) for article in relevant_articles],
            'filter_threshold': self.threshold,
            'processing_stats': {
                'batches_processed': processed_batches,
                'success_rate': data_stats.success_rate,
                'processing_time_seconds': data_stats.processing_time
            },
            'cost_summary': self.cost_tracker.generate_cost_report()['summary'],
            'timestamp': datetime.now().isoformat(),
            'dry_run': self.dry_run
        }
        
        # 寫入輸出檔案
        with self.output().open('w') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        # 記錄摘要
        filter_rate = (len(relevant_articles) / total_articles) * 100 if total_articles > 0 else 0
        logger.info(f"✅ Step 1 完成:")
        logger.info(f"  處理文章數: {total_articles}")
        logger.info(f"  篩選出文章: {len(relevant_articles)}")
        logger.info(f"  篩選率: {filter_rate:.1f}%")
        self.log_cost_summary()
        
        return result
    
    def _get_default_batch_size(self) -> int:
        """獲取預設批量大小"""
        mode_mapping = {
            'economy': 50,
            'balanced': 20,
            'precision': 1
        }
        return mode_mapping.get(self.processing_mode, 20)
    
    def _analyze_batch(self, articles: List[Article], analyzer, batch_id: str) -> List[Article]:
        """分析單個批次"""
        try:
            response = analyzer.analyze(articles, threshold=self.threshold)
            
            if response.success:
                # 記錄成本
                self.cost_tracker.record_api_call(
                    call_type="step1_title_analysis",
                    input_tokens=response.input_tokens,
                    output_tokens=response.output_tokens,
                    response_time=response.response_time,
                    success=True,
                    batch_id=batch_id,
                    batch_size=response.batch_size,
                    articles_processed=response.items_processed
                )
                
                # 篩選超過門檻的文章
                return [a for a in articles if hasattr(a, 'relevance_score') and a.relevance_score >= self.threshold]
            else:
                logger.error(f"❌ 批次分析失敗 {batch_id}: {response.error_message}")
                return []
                
        except Exception as e:
            logger.error(f"💥 批次分析異常 {batch_id}: {e}")
            return []
    
    def _save_progress_checkpoint(self, relevant_articles: List[Article], processed_batches: int, total_articles: int):
        """保存進度檢查點"""
        checkpoint_data = {
            'relevant_articles': [self._article_to_dict(article) for article in relevant_articles],
            'processed_batches': processed_batches,
            'total_articles': total_articles,
            'cost_summary': self.cost_tracker.generate_cost_report()['summary']
        }
        
        self.save_checkpoint(checkpoint_data)
    
    def resume_from_checkpoint(self, checkpoint_data: Dict[str, Any]) -> Dict[str, Any]:
        """從檢查點恢復執行"""
        logger.info(f"📁 從檢查點恢復: 已處理 {checkpoint_data['processed_batches']} 批次")
        
        # 重新從檢查點狀態開始
        # 簡化版本：直接返回檢查點結果（實際應用中可能需要更複雜的恢復邏輯）
        relevant_articles_data = checkpoint_data['relevant_articles']
        
        result = {
            'input_file': str(self.input_file),
            'total_articles_processed': checkpoint_data['total_articles'],
            'relevant_articles_count': len(relevant_articles_data),
            'relevant_articles': relevant_articles_data,
            'filter_threshold': self.threshold,
            'processing_stats': {
                'batches_processed': checkpoint_data['processed_batches'],
                'resumed_from_checkpoint': True
            },
            'cost_summary': checkpoint_data['cost_summary'],
            'timestamp': datetime.now().isoformat(),
            'dry_run': self.dry_run
        }
        
        # 寫入輸出檔案
        with self.output().open('w') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        logger.info(f"✅ 從檢查點恢復完成: {len(relevant_articles_data)} 篇相關文章")
        return result
    
    def _article_to_dict(self, article: Article) -> Dict[str, Any]:
        """將 Article 對象轉換為字典"""
        return {
            'id': article.id,
            'title': article.title,
            'url': article.url,
            'publish_time': article.publish_time.isoformat() if article.publish_time else None,
            'source': article.source,
            'relevance_score': getattr(article, 'relevance_score', None),
            'urgency_level': getattr(article, 'urgency_level', None),
            'confidence': getattr(article, 'confidence', None)
        }