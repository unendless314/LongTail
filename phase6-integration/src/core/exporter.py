"""
Phase 6 輸出系統

提供多格式專案輸出和去重功能：
- CSV 格式（Excel 友好，MVP 階段）
- JSON 格式（結構化資料，生產階段）
- JSONL 格式（串流友好，大量資料）
- 去重機制（URL、項目名稱、內容相似度）
- 檔案命名規範和輪轉策略

設計原則：
- 多格式支援，根據使用場景選擇
- 智能去重，避免重複項目
- 檔案命名標準化，支援歷史追蹤
- 成本透明度，包含處理成本統計
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import List, Dict, Any, Optional, Set, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime
import logging
import json
import csv
import hashlib
from difflib import SequenceMatcher

from .models import Article

logger = logging.getLogger(__name__)


@dataclass
class ProjectDiscovery:
    """發現的項目資料結構"""
    
    # 基本資訊
    id: str
    name: str
    description: str
    confidence_score: float
    discovered_at: datetime
    
    # 分類和階段
    category: Optional[str] = None
    stage: Optional[str] = None
    timing_sensitivity: Optional[str] = None
    
    # 技術資訊
    official_website: Optional[str] = None
    token_symbol: Optional[str] = None
    blockchain: Optional[str] = None
    
    # 來源追蹤
    source_articles: List[Article] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    
    # AI 分析結果
    analysis: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典格式（用於序列化）"""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'confidence_score': self.confidence_score,
            'discovered_at': self.discovered_at.isoformat(),
            'category': self.category,
            'stage': self.stage,
            'timing_sensitivity': self.timing_sensitivity,
            'official_website': self.official_website,
            'token_symbol': self.token_symbol,
            'blockchain': self.blockchain,
            'source_articles': [
                {
                    'url': article.url,
                    'title': article.title,
                    'published_at': article.publish_time.isoformat() if article.publish_time else None,
                    'relevance_score': article.relevance_score
                }
                for article in self.source_articles
            ],
            'tags': self.tags,
            'analysis': self.analysis
        }
    
    def get_dedup_key(self) -> str:
        """取得去重用的唯一鍵"""
        # 使用項目名稱和主要 URL 的組合作為去重鍵
        key_components = [self.name.lower().strip()]
        if self.official_website:
            key_components.append(self.official_website.lower().strip())
        return '|'.join(key_components)
    
    def get_content_hash(self) -> str:
        """取得內容雜湊（用於相似度比較）"""
        content = f"{self.name} {self.description} {self.category or ''}"
        return hashlib.md5(content.lower().encode()).hexdigest()


@dataclass
class ExportConfig:
    """輸出配置"""
    
    # 檔案格式
    output_formats: List[str] = field(default_factory=lambda: ['csv', 'json'])
    output_directory: Path = field(default_factory=lambda: Path("data/output"))
    
    # 檔案命名
    filename_template: str = "projects_{timestamp}"
    timestamp_format: str = "%Y%m%d_%H%M%S"
    
    # 去重設定
    enable_deduplication: bool = True
    similarity_threshold: float = 0.8     # 內容相似度閾值
    similarity_window_size: int = 50      # 相似度比較窗口大小（回應 AI 建議）
    url_dedup_enabled: bool = True        # URL 去重
    name_dedup_enabled: bool = True       # 項目名稱去重
    
    # 品質控制
    min_confidence_score: float = 0.0     # 最低信心度
    max_results: Optional[int] = None     # 最大輸出數量
    
    # 元資料
    include_metadata: bool = True         # 包含處理元資料
    include_source_articles: bool = True  # 包含來源文章
    
    def __post_init__(self):
        """確保配置合法性"""
        self.output_directory = Path(self.output_directory)
        if self.similarity_threshold < 0 or self.similarity_threshold > 1:
            self.similarity_threshold = 0.8
        if self.min_confidence_score < 0:
            self.min_confidence_score = 0.0


@dataclass
class DeduplicationStats:
    """去重統計"""
    
    total_projects: int = 0
    url_duplicates_removed: int = 0
    name_duplicates_removed: int = 0
    similarity_duplicates_removed: int = 0
    final_unique_projects: int = 0
    
    @property
    def total_duplicates_removed(self) -> int:
        return (self.url_duplicates_removed + 
                self.name_duplicates_removed + 
                self.similarity_duplicates_removed)
    
    @property
    def deduplication_rate(self) -> float:
        if self.total_projects == 0:
            return 0.0
        return self.total_duplicates_removed / self.total_projects


class ProjectDeduplicator:
    """項目去重器"""
    
    def __init__(self, config: ExportConfig):
        self.config = config
        self.stats = DeduplicationStats()
        
        # 去重追蹤集合
        self.seen_urls: Set[str] = set()
        self.seen_names: Set[str] = set()
        self.seen_hashes: Set[str] = set()
        self.processed_projects: List[ProjectDiscovery] = []
    
    def deduplicate_projects(self, projects: List[ProjectDiscovery]) -> List[ProjectDiscovery]:
        """
        執行項目去重
        
        Args:
            projects: 原始項目列表
            
        Returns:
            去重後的項目列表
        """
        if not self.config.enable_deduplication:
            logger.info("去重功能已停用，直接返回原始列表")
            return projects
        
        logger.info(f"開始去重處理，原始項目數量: {len(projects)}")
        self.stats.total_projects = len(projects)
        
        unique_projects = []
        
        for project in projects:
            if self._is_duplicate(project):
                continue
            
            unique_projects.append(project)
            self._add_to_tracking_sets(project)
        
        self.stats.final_unique_projects = len(unique_projects)
        self._log_dedup_stats()
        
        return unique_projects
    
    def _is_duplicate(self, project: ProjectDiscovery) -> bool:
        """檢查項目是否為重複"""
        
        # URL 去重
        if self.config.url_dedup_enabled and project.official_website:
            normalized_url = project.official_website.lower().strip()
            if normalized_url in self.seen_urls:
                self.stats.url_duplicates_removed += 1
                logger.debug(f"URL 重複: {project.name} - {normalized_url}")
                return True
        
        # 項目名稱去重
        if self.config.name_dedup_enabled:
            normalized_name = project.name.lower().strip()
            if normalized_name in self.seen_names:
                self.stats.name_duplicates_removed += 1
                logger.debug(f"名稱重複: {normalized_name}")
                return True
        
        # 內容相似度去重
        if self._is_content_similar(project):
            self.stats.similarity_duplicates_removed += 1
            logger.debug(f"內容相似: {project.name}")
            return True
        
        return False
    
    def _is_content_similar(self, project: ProjectDiscovery) -> bool:
        """檢查內容相似度"""
        project_hash = project.get_content_hash()
        
        # 檢查完全相同的雜湊
        if project_hash in self.seen_hashes:
            return True
        
        # 檢查與現有項目的相似度（使用可配置的窗口大小）
        current_content = f"{project.name} {project.description}"
        window_size = self.config.similarity_window_size
        
        for existing_project in self.processed_projects[-window_size:]:
            existing_content = f"{existing_project.name} {existing_project.description}"
            similarity = SequenceMatcher(None, current_content.lower(), existing_content.lower()).ratio()
            
            if similarity >= self.config.similarity_threshold:
                logger.debug(f"高相似度項目: {project.name} vs {existing_project.name} (similarity: {similarity:.2f})")
                return True
        
        return False
    
    def _add_to_tracking_sets(self, project: ProjectDiscovery):
        """將項目加入追蹤集合"""
        if project.official_website:
            self.seen_urls.add(project.official_website.lower().strip())
        
        self.seen_names.add(project.name.lower().strip())
        self.seen_hashes.add(project.get_content_hash())
        self.processed_projects.append(project)
    
    def _log_dedup_stats(self):
        """記錄去重統計"""
        logger.info("去重處理完成:")
        logger.info(f"  原始項目數: {self.stats.total_projects}")
        logger.info(f"  URL 重複移除: {self.stats.url_duplicates_removed}")
        logger.info(f"  名稱重複移除: {self.stats.name_duplicates_removed}")
        logger.info(f"  相似度重複移除: {self.stats.similarity_duplicates_removed}")
        logger.info(f"  最終唯一項目: {self.stats.final_unique_projects}")
        logger.info(f"  去重率: {self.stats.deduplication_rate:.1%}")
    
    def get_stats(self) -> DeduplicationStats:
        """取得去重統計"""
        return self.stats


class BaseExporter(ABC):
    """輸出器抽象基類"""
    
    def __init__(self, config: ExportConfig):
        self.config = config
        self.deduplicator = ProjectDeduplicator(config)
    
    @abstractmethod
    def get_file_extension(self) -> str:
        """取得檔案副檔名"""
        pass
    
    @abstractmethod
    def _write_projects(self, projects: List[ProjectDiscovery], 
                       output_path: Path, metadata: Dict[str, Any]) -> None:
        """寫入項目資料（由子類實作）"""
        pass
    
    def export_projects(self, projects: List[ProjectDiscovery], 
                       processing_metadata: Optional[Dict[str, Any]] = None) -> Path:
        """
        匯出項目資料
        
        Args:
            projects: 項目列表
            processing_metadata: 處理元資料
            
        Returns:
            輸出檔案路徑
        """
        # 前置處理
        filtered_projects = self._filter_projects(projects)
        unique_projects = self.deduplicator.deduplicate_projects(filtered_projects)
        
        # 準備輸出
        self.config.output_directory.mkdir(parents=True, exist_ok=True)
        output_path = self._generate_output_path()
        
        # 準備元資料
        metadata = self._prepare_metadata(unique_projects, processing_metadata)
        
        # 執行寫入
        logger.info(f"匯出 {len(unique_projects)} 個項目到: {output_path}")
        self._write_projects(unique_projects, output_path, metadata)
        
        return output_path
    
    def _filter_projects(self, projects: List[ProjectDiscovery]) -> List[ProjectDiscovery]:
        """篩選項目"""
        filtered = []
        
        for project in projects:
            if project.confidence_score < self.config.min_confidence_score:
                logger.debug(f"信心度過低，跳過項目: {project.name} (score: {project.confidence_score})")
                continue
            
            filtered.append(project)
        
        # 依信心度排序
        filtered.sort(key=lambda p: p.confidence_score, reverse=True)
        
        # 限制數量
        if self.config.max_results:
            filtered = filtered[:self.config.max_results]
        
        logger.info(f"篩選後項目數量: {len(filtered)} (原始: {len(projects)})")
        return filtered
    
    def _generate_output_path(self) -> Path:
        """產生輸出檔案路徑"""
        timestamp = datetime.now().strftime(self.config.timestamp_format)
        filename = self.config.filename_template.format(timestamp=timestamp)
        filename += self.get_file_extension()
        
        return self.config.output_directory / filename
    
    def _prepare_metadata(self, projects: List[ProjectDiscovery], 
                         processing_metadata: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """準備元資料"""
        metadata = {
            'generated_at': datetime.now().isoformat(),
            'total_projects': len(projects),
            'deduplication_stats': self.deduplicator.get_stats().__dict__,
            'export_config': {
                'formats': self.config.output_formats,
                'min_confidence': self.config.min_confidence_score,
                'max_results': self.config.max_results,
                'deduplication_enabled': self.config.enable_deduplication
            }
        }
        
        if processing_metadata:
            metadata['processing_summary'] = processing_metadata
        
        return metadata


class CSVExporter(BaseExporter):
    """CSV 格式輸出器（Excel 友好）"""
    
    def get_file_extension(self) -> str:
        return '.csv'
    
    def _write_projects(self, projects: List[ProjectDiscovery], 
                       output_path: Path, metadata: Dict[str, Any]) -> None:
        """寫入 CSV 格式"""
        with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            
            # 寫入表頭
            headers = [
                'ID', '項目名稱', '描述', '信心度', '發現時間',
                '分類', '階段', '時效性', '官方網站', '代幣符號', '區塊鏈',
                '來源文章數', '標籤', '分析結果'
            ]
            writer.writerow(headers)
            
            # 寫入項目資料
            for project in projects:
                row = [
                    project.id,
                    project.name,
                    project.description,
                    project.confidence_score,
                    project.discovered_at.strftime('%Y-%m-%d %H:%M'),
                    project.category or '',
                    project.stage or '',
                    project.timing_sensitivity or '',
                    project.official_website or '',
                    project.token_symbol or '',
                    project.blockchain or '',
                    len(project.source_articles),
                    ', '.join(project.tags),
                    json.dumps(project.analysis, ensure_ascii=False) if project.analysis else ''
                ]
                writer.writerow(row)
        
        logger.info(f"CSV 檔案已寫入: {output_path}")


class JSONExporter(BaseExporter):
    """JSON 格式輸出器（結構化完整資料）"""
    
    def get_file_extension(self) -> str:
        return '.json'
    
    def _write_projects(self, projects: List[ProjectDiscovery], 
                       output_path: Path, metadata: Dict[str, Any]) -> None:
        """寫入 JSON 格式"""
        output_data = {
            'metadata': metadata,
            'projects': [project.to_dict() for project in projects]
        }
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)
        
        logger.info(f"JSON 檔案已寫入: {output_path}")


class JSONLExporter(BaseExporter):
    """JSONL 格式輸出器（串流友好）"""
    
    def get_file_extension(self) -> str:
        return '.jsonl'
    
    def _write_projects(self, projects: List[ProjectDiscovery], 
                       output_path: Path, metadata: Dict[str, Any]) -> None:
        """寫入 JSONL 格式"""
        with open(output_path, 'w', encoding='utf-8') as f:
            # 第一行寫入元資料
            if self.config.include_metadata:
                metadata_line = {'_metadata': metadata}
                f.write(json.dumps(metadata_line, ensure_ascii=False) + '\n')
            
            # 逐行寫入項目資料
            for project in projects:
                f.write(json.dumps(project.to_dict(), ensure_ascii=False) + '\n')
        
        logger.info(f"JSONL 檔案已寫入: {output_path}")


class ExportManager:
    """輸出管理器，支援多格式同時匯出"""
    
    def __init__(self, config: ExportConfig):
        self.config = config
        self.exporters = self._create_exporters()
    
    def _create_exporters(self) -> Dict[str, BaseExporter]:
        """建立輸出器"""
        exporters = {}
        
        for format_name in self.config.output_formats:
            if format_name == 'csv':
                exporters['csv'] = CSVExporter(self.config)
            elif format_name == 'json':
                exporters['json'] = JSONExporter(self.config)
            elif format_name == 'jsonl':
                exporters['jsonl'] = JSONLExporter(self.config)
            else:
                logger.warning(f"不支援的輸出格式: {format_name}")
        
        return exporters
    
    def export_all_formats(self, projects: List[ProjectDiscovery], 
                          processing_metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Path]:
        """
        匯出所有格式
        
        Args:
            projects: 項目列表
            processing_metadata: 處理元資料
            
        Returns:
            格式名稱對應檔案路徑的字典
        """
        logger.info(f"開始匯出，支援格式: {list(self.exporters.keys())}")
        
        output_paths = {}
        
        for format_name, exporter in self.exporters.items():
            try:
                output_path = exporter.export_projects(projects, processing_metadata)
                output_paths[format_name] = output_path
                logger.info(f"{format_name.upper()} 格式匯出完成: {output_path}")
                
            except Exception as e:
                logger.error(f"{format_name.upper()} 格式匯出失敗: {e}")
                raise
        
        return output_paths
    
    def get_supported_formats(self) -> List[str]:
        """取得支援的格式列表"""
        return ['csv', 'json', 'jsonl']


# 便利函數
def create_export_manager(output_formats: Optional[List[str]] = None,
                         output_directory: Optional[Union[str, Path]] = None,
                         enable_deduplication: bool = True,
                         min_confidence_score: float = 0.0) -> ExportManager:
    """
    建立輸出管理器（便利函數）
    
    Args:
        output_formats: 輸出格式列表
        output_directory: 輸出目錄
        enable_deduplication: 是否啟用去重
        min_confidence_score: 最低信心度
        
    Returns:
        ExportManager 實例
    """
    config = ExportConfig(
        output_formats=output_formats or ['csv', 'json'],
        output_directory=Path(output_directory) if output_directory else Path("data/output"),
        enable_deduplication=enable_deduplication,
        min_confidence_score=min_confidence_score
    )
    
    return ExportManager(config)