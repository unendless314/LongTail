"""
Phase 6 完整流程編排任務

Luigi WrapperTask 實作 - 編排完整的 Step 1→2→3 流程，
提供統一的入口點和結果整合。
"""

import luigi
import json
import logging
from pathlib import Path
from typing import Dict, Any
from datetime import datetime

from .base_task import Phase6Task
from .title_filter_task import TitleFilterTask
from .content_crawl_task import ContentCrawlTask
from .project_analysis_task import ProjectAnalysisTask
from core.exporter import ExportManager, ExportConfig, create_export_manager

logger = logging.getLogger(__name__)


class Phase6Pipeline(luigi.WrapperTask):
    """Phase 6 完整流程編排任務"""
    
    # 流程參數
    input_file = luigi.Parameter()
    budget = luigi.FloatParameter(default=50.0)
    processing_mode = luigi.Parameter(default='balanced')
    dry_run = luigi.BoolParameter(default=False)
    
    # 輸出參數
    output_format = luigi.Parameter(default='csv,json')
    output_directory = luigi.Parameter(default='data/output')
    min_confidence_score = luigi.FloatParameter(default=0.7)
    
    def requires(self):
        """定義任務依賴關係"""
        return [
            TitleFilterTask(
                input_file=self.input_file,
                budget=self.budget,
                processing_mode=self.processing_mode,
                dry_run=self.dry_run
            ),
            ContentCrawlTask(
                input_file=self.input_file,
                budget=self.budget,
                processing_mode=self.processing_mode,
                dry_run=self.dry_run
            ),
            ProjectAnalysisTask(
                input_file=self.input_file,
                budget=self.budget,
                processing_mode=self.processing_mode,
                dry_run=self.dry_run
            )
        ]
    
    def output(self):
        """定義流程輸出"""
        output_dir = Path(self.output_directory)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # 基於參數生成唯一檔名
        import hashlib
        param_str = f"{self.input_file}_{self.processing_mode}_{self.budget}_{self.dry_run}"
        param_hash = hashlib.md5(param_str.encode()).hexdigest()[:8]
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"phase6_pipeline_{timestamp}_{param_hash}.json"
        
        return luigi.LocalTarget(str(output_dir / filename))
    
    def run(self):
        """執行完整流程並整合結果"""
        logger.info(f"🚀 開始執行 Phase 6 完整流程")
        logger.info(f"  輸入檔案: {self.input_file}")
        logger.info(f"  處理模式: {self.processing_mode}")
        logger.info(f"  預算: ${self.budget}")
        logger.info(f"  輸出格式: {self.output_format}")
        logger.info(f"  模擬模式: {self.dry_run}")
        
        # 讀取各步驟結果
        step1_result = self._read_step_result(0, "標題篩選")
        step2_result = self._read_step_result(1, "內容獲取")  
        step3_result = self._read_step_result(2, "項目分析")
        
        # 整合流程結果
        pipeline_result = {
            'pipeline_info': {
                'input_file': self.input_file,
                'processing_mode': self.processing_mode,
                'budget': self.budget,
                'dry_run': self.dry_run,
                'output_formats': self.output_format.split(','),
                'execution_timestamp': datetime.now().isoformat()
            },
            'step1_summary': {
                'total_articles': step1_result.get('total_articles_processed', 0),
                'relevant_articles': step1_result.get('relevant_articles_count', 0),
                'filter_rate': self._calculate_filter_rate(step1_result)
            },
            'step2_summary': {
                'articles_to_crawl': step2_result.get('step1_articles_count', 0),
                'successfully_crawled': step2_result.get('crawled_articles_count', 0),
                'crawl_success_rate': step2_result.get('crawl_stats', {}).get('success_rate', 0)
            },
            'step3_summary': {
                'articles_analyzed': step3_result.get('step2_articles_count', 0),
                'projects_discovered': step3_result.get('projects_discovered', 0),
                'discovery_rate': self._calculate_discovery_rate(step3_result)
            },
            'overall_summary': {
                'input_articles': step1_result.get('total_articles_processed', 0),
                'final_projects': step3_result.get('projects_discovered', 0),
                'overall_success_rate': self._calculate_overall_success_rate(step1_result, step3_result),
                'total_cost': self._calculate_total_cost([step1_result, step2_result, step3_result])
            },
            'projects': step3_result.get('projects', []),
            'detailed_results': {
                'step1': step1_result,
                'step2': step2_result,
                'step3': step3_result
            }
        }
        
        # 寫入流程結果
        with self.output().open('w') as f:
            json.dump(pipeline_result, f, ensure_ascii=False, indent=2)
        
        # 執行專案匯出
        if step3_result.get('projects'):
            self._export_projects(step3_result['projects'], pipeline_result)
        
        # 記錄流程摘要
        self._log_pipeline_summary(pipeline_result)
        
        logger.info(f"✅ Phase 6 完整流程執行完成")
    
    def _read_step_result(self, input_index: int, step_name: str) -> Dict[str, Any]:
        """讀取指定步驟的結果"""
        try:
            with self.input()[input_index].open('r') as f:
                result = json.load(f)
            logger.info(f"📋 成功讀取 {step_name} 結果")
            return result
        except Exception as e:
            logger.error(f"❌ 讀取 {step_name} 結果失敗: {e}")
            return {}
    
    def _calculate_filter_rate(self, step1_result: Dict[str, Any]) -> float:
        """計算篩選率"""
        total = step1_result.get('total_articles_processed', 0)
        relevant = step1_result.get('relevant_articles_count', 0)
        return (relevant / total * 100) if total > 0 else 0.0
    
    def _calculate_discovery_rate(self, step3_result: Dict[str, Any]) -> float:
        """計算項目發現率"""
        analyzed = step3_result.get('step2_articles_count', 0)
        discovered = step3_result.get('projects_discovered', 0)
        return (discovered / analyzed * 100) if analyzed > 0 else 0.0
    
    def _calculate_overall_success_rate(self, step1_result: Dict[str, Any], step3_result: Dict[str, Any]) -> float:
        """計算整體成功率"""
        input_articles = step1_result.get('total_articles_processed', 0)
        final_projects = step3_result.get('projects_discovered', 0)
        return (final_projects / input_articles * 100) if input_articles > 0 else 0.0
    
    def _calculate_total_cost(self, step_results: list) -> float:
        """計算總成本"""
        total_cost = 0.0
        for result in step_results:
            cost_summary = result.get('cost_summary', {})
            total_cost += cost_summary.get('total_cost', 0.0)
        return total_cost
    
    def _export_projects(self, projects: list, pipeline_result: Dict[str, Any]) -> None:
        """匯出項目結果"""
        logger.info(f"📤 開始匯出 {len(projects)} 個項目...")
        
        try:
            # 創建匯出配置
            export_formats = self.output_format.split(',')
            export_config = ExportConfig(
                output_formats=export_formats,
                output_directory=Path(self.output_directory),
                min_confidence_score=self.min_confidence_score,
                enable_deduplication=True
            )
            
            # 轉換項目格式並創建 ProjectDiscovery 對象
            project_objects = self._convert_to_project_objects(projects)
            
            # 執行匯出
            export_manager = ExportManager(export_config)
            
            # 準備處理元資料
            processing_metadata = {
                'input_file': self.input_file,
                'processing_mode': self.processing_mode,
                'pipeline_summary': pipeline_result['overall_summary'],
                'execution_timestamp': pipeline_result['pipeline_info']['execution_timestamp'],
                'dry_run': self.dry_run
            }
            
            output_paths = export_manager.export_all_formats(project_objects, processing_metadata)
            
            # 記錄匯出結果
            logger.info(f"✅ 項目匯出完成:")
            for format_name, path in output_paths.items():
                logger.info(f"  {format_name.upper()}: {path}")
            
        except Exception as e:
            logger.error(f"💥 項目匯出失敗: {e}")
    
    def _convert_to_project_objects(self, projects: list) -> list:
        """將項目字典轉換為 ProjectDiscovery 對象"""
        from core.exporter import ProjectDiscovery
        from core.models import Article
        
        project_objects = []
        
        for project_data in projects:
            try:
                # 轉換來源文章
                source_articles = []
                for article_data in project_data.get('source_articles', []):
                    article = Article(
                        id=article_data.get('id', ''),
                        title=article_data.get('title', ''),
                        url=article_data.get('url', ''),
                        source=article_data.get('source', ''),
                        publish_time=None  # 簡化處理
                    )
                    source_articles.append(article)
                
                # 創建 ProjectDiscovery 對象
                project = ProjectDiscovery(
                    id=project_data['id'],
                    name=project_data['name'],
                    description=project_data['description'],
                    confidence_score=project_data['confidence_score'],
                    discovered_at=datetime.fromisoformat(project_data['discovered_at']),
                    category=project_data.get('category'),
                    stage=project_data.get('stage'),
                    timing_sensitivity=project_data.get('timing_sensitivity'),
                    official_website=project_data.get('official_website'),
                    token_symbol=project_data.get('token_symbol'),
                    blockchain=project_data.get('blockchain'),
                    tags=project_data.get('tags', []),
                    source_articles=source_articles,
                    analysis=project_data.get('analysis', {})
                )
                
                project_objects.append(project)
                
            except Exception as e:
                logger.error(f"⚠️  轉換項目時發生錯誤: {e}")
                continue
        
        return project_objects
    
    def _log_pipeline_summary(self, pipeline_result: Dict[str, Any]) -> None:
        """記錄流程摘要"""
        overall = pipeline_result['overall_summary']
        
        logger.info("=" * 60)
        logger.info("🎯 Phase 6 流程執行摘要:")
        logger.info("=" * 60)
        logger.info(f"  輸入文章數: {overall['input_articles']}")
        logger.info(f"  發現項目數: {overall['final_projects']}")
        logger.info(f"  整體成功率: {overall['overall_success_rate']:.2f}%")
        logger.info(f"  總處理成本: ${overall['total_cost']:.4f}")
        logger.info(f"  處理模式: {self.processing_mode}")
        logger.info(f"  輸出格式: {self.output_format}")
        logger.info("=" * 60)