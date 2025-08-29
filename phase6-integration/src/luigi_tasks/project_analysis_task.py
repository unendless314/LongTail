"""
Step 3: 項目深度分析任務

Luigi 任務實作 - 對已爬取內容進行深度 AI 分析，提取項目資訊。
支援批量處理和檢查點恢復。
"""

import luigi
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

from .base_task import Phase6Task
from .content_crawl_task import ContentCrawlTask
from core.models import Article
from core.exporter import ProjectDiscovery
from ai.factory import create_project_analyzer

logger = logging.getLogger(__name__)


class ProjectAnalysisTask(Phase6Task):
    """Step 3: 項目深度分析任務"""
    
    # 任務特定參數
    min_confidence = luigi.FloatParameter(default=0.7)
    analysis_batch_size = luigi.IntParameter(default=5)
    enable_batching = luigi.BoolParameter(default=True)
    
    def requires(self):
        """依賴 Step 2 內容獲取任務"""
        return ContentCrawlTask(
            input_file=self.input_file,
            budget=self.budget,
            processing_mode=self.processing_mode,
            dry_run=self.dry_run
        )
    
    def output(self):
        """定義任務輸出"""
        output_path = self.get_unique_output_path(suffix="_projects.json")
        return luigi.LocalTarget(str(output_path))
    
    def run_task(self) -> Dict[str, Any]:
        """執行項目深度分析任務"""
        logger.info(f"🔍 開始 Step 3: 項目深度分析任務")
        logger.info(f"  最小信心度: {self.min_confidence}")
        logger.info(f"  分析批量: {self.analysis_batch_size}")
        logger.info(f"  啟用批量處理: {self.enable_batching}")
        
        # 讀取 Step 2 結果
        with self.input().open('r') as f:
            step2_result = json.load(f)
        
        crawled_articles = step2_result['crawled_articles']
        logger.info(f"📋 從 Step 2 獲得 {len(crawled_articles)} 篇已爬取文章")
        
        if not crawled_articles:
            logger.info("⏭️  沒有已爬取文章，跳過 Step 3")
            result = self._create_empty_result(step2_result)
            self._write_result(result)
            return result
        
        # 轉換為 Article 對象供 AI 分析使用
        articles = self._convert_to_articles(crawled_articles)
        
        # 創建 AI 分析器
        project_analyzer = create_project_analyzer(
            mock_mode=self.dry_run,
            batch_size=self.analysis_batch_size,
            enable_batching=self.enable_batching and self.processing_mode != 'precision',
            max_retries=3,
            timeout_seconds=120
        )
        
        # 預算檢查
        estimated_cost = len(articles) * 500 * self.cost_tracker.model_tier.input_price_per_1k / 1000
        if not self.cost_tracker.check_budget_before_call(estimated_cost):
            logger.error("⛔ Step 3 預算不足，停止處理")
            result = self._create_budget_exceeded_result(step2_result)
            self._write_result(result)
            return result
        
        # 執行項目分析
        logger.info(f"🤖 開始深度項目分析...")
        projects = self._analyze_projects(articles, project_analyzer)
        
        # 創建結果
        result = {
            'input_file': str(self.input_file),
            'step2_articles_count': len(crawled_articles),
            'projects_discovered': len(projects),
            'projects': [self._project_to_dict(project) for project in projects],
            'analysis_settings': {
                'min_confidence': self.min_confidence,
                'analysis_batch_size': self.analysis_batch_size,
                'enable_batching': self.enable_batching
            },
            'cost_summary': self.cost_tracker.generate_cost_report()['summary'],
            'timestamp': datetime.now().isoformat(),
            'dry_run': self.dry_run
        }
        
        # 寫入輸出檔案
        self._write_result(result)
        
        # 記錄摘要
        discovery_rate = (len(projects) / len(crawled_articles)) * 100 if crawled_articles else 0
        logger.info(f"✅ Step 3 完成:")
        logger.info(f"  分析文章數: {len(crawled_articles)}")
        logger.info(f"  發現項目數: {len(projects)}")
        logger.info(f"  發現率: {discovery_rate:.1f}%")
        self.log_cost_summary()
        
        return result
    
    def _convert_to_articles(self, crawled_articles: List[Dict[str, Any]]) -> List[Article]:
        """將爬取結果轉換為 Article 對象"""
        articles = []
        
        for article_data in crawled_articles:
            try:
                # 解析時間
                publish_time = None
                if article_data.get('publish_time'):
                    publish_time = datetime.fromisoformat(article_data['publish_time'].replace('Z', '+00:00'))
                
                article = Article(
                    id=article_data['id'],
                    title=article_data['title'],
                    url=article_data['url'],
                    publish_time=publish_time,
                    source=article_data['source'],
                    content=article_data.get('content', '')  # 使用爬取的內容
                )
                
                # 保留 Step 1 的分析結果
                if 'relevance_score' in article_data:
                    article.relevance_score = article_data['relevance_score']
                if 'urgency_level' in article_data:
                    article.urgency_level = article_data['urgency_level']
                if 'confidence' in article_data:
                    article.confidence = article_data['confidence']
                
                articles.append(article)
                
            except Exception as e:
                logger.error(f"⚠️  轉換文章時發生錯誤: {e}")
                continue
        
        logger.info(f"📝 成功轉換 {len(articles)} 篇文章供分析")
        return articles
    
    def _analyze_projects(self, articles: List[Article], analyzer) -> List[ProjectDiscovery]:
        """分析文章並發現項目"""
        try:
            response = analyzer.analyze(articles, min_confidence=self.min_confidence)
            
            if response.success:
                # 記錄成本
                self.cost_tracker.record_api_call(
                    call_type="step3_content_analysis",
                    input_tokens=response.input_tokens,
                    output_tokens=response.output_tokens,
                    response_time=response.response_time,
                    success=True,
                    batch_id="step3_analysis",
                    batch_size=response.batch_size,
                    articles_processed=response.items_processed
                )
                
                return response.content
            else:
                logger.error(f"❌ 項目分析失敗: {response.error_message}")
                return []
                
        except Exception as e:
            logger.error(f"💥 項目分析異常: {e}")
            return []
    
    def _project_to_dict(self, project: ProjectDiscovery) -> Dict[str, Any]:
        """將 ProjectDiscovery 對象轉換為字典"""
        return {
            'id': project.id,
            'name': project.name,
            'description': project.description,
            'confidence_score': project.confidence_score,
            'discovered_at': project.discovered_at.isoformat(),
            'category': project.category,
            'stage': project.stage,
            'timing_sensitivity': project.timing_sensitivity,
            'official_website': project.official_website,
            'token_symbol': project.token_symbol,
            'blockchain': project.blockchain,
            'tags': project.tags,
            'source_articles': [
                {
                    'url': article.url,
                    'title': article.title,
                    'source': article.source
                } for article in project.source_articles
            ],
            'analysis': project.analysis
        }
    
    def _create_empty_result(self, step2_result: Dict[str, Any]) -> Dict[str, Any]:
        """創建空結果（當沒有文章需要分析時）"""
        return {
            'input_file': str(self.input_file),
            'step2_articles_count': 0,
            'projects_discovered': 0,
            'projects': [],
            'analysis_settings': {
                'min_confidence': self.min_confidence,
                'analysis_batch_size': self.analysis_batch_size,
                'enable_batching': self.enable_batching,
                'empty_input': True
            },
            'cost_summary': self.cost_tracker.generate_cost_report()['summary'],
            'timestamp': datetime.now().isoformat(),
            'dry_run': self.dry_run
        }
    
    def _create_budget_exceeded_result(self, step2_result: Dict[str, Any]) -> Dict[str, Any]:
        """創建預算超支結果"""
        return {
            'input_file': str(self.input_file),
            'step2_articles_count': len(step2_result.get('crawled_articles', [])),
            'projects_discovered': 0,
            'projects': [],
            'analysis_settings': {
                'min_confidence': self.min_confidence,
                'analysis_batch_size': self.analysis_batch_size,
                'enable_batching': self.enable_batching,
                'budget_exceeded': True
            },
            'cost_summary': self.cost_tracker.generate_cost_report()['summary'],
            'timestamp': datetime.now().isoformat(),
            'dry_run': self.dry_run
        }
    
    def _write_result(self, result: Dict[str, Any]) -> None:
        """寫入結果檔案"""
        with self.output().open('w') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    
    def resume_from_checkpoint(self, checkpoint_data: Dict[str, Any]) -> Dict[str, Any]:
        """從檢查點恢復項目分析任務"""
        logger.info(f"📁 從檢查點恢復項目分析任務")
        
        # 簡化版本：重新執行完整任務
        # 實際應用中應該跳過已分析的文章
        logger.info("重新執行完整項目分析任務（簡化恢復）")
        return self.run_task()