"""
Exporter 和去重系統測試
"""

import pytest
from pathlib import Path
import json
import csv
import tempfile
import shutil
from datetime import datetime

from src.core.exporter import (
    ProjectDiscovery, ExportConfig, ExportManager, ProjectDeduplicator,
    CSVExporter, JSONExporter, JSONLExporter,
    create_export_manager, DeduplicationStats
)
from src.core.models import Article


class TestProjectDiscovery:
    """ProjectDiscovery 測試"""
    
    def test_project_discovery_creation(self):
        """測試 ProjectDiscovery 創建"""
        project = ProjectDiscovery(
            id="test_001",
            name="Test Project",
            description="A test project",
            confidence_score=0.85,
            discovered_at=datetime.now()
        )
        
        assert project.id == "test_001"
        assert project.name == "Test Project"
        assert project.confidence_score == 0.85
        assert project.category is None
        assert len(project.source_articles) == 0
    
    def test_to_dict_conversion(self):
        """測試字典轉換"""
        project = ProjectDiscovery(
            id="test_001",
            name="Test Project",
            description="A test project",
            confidence_score=0.85,
            discovered_at=datetime(2024, 1, 15, 10, 30),
            category="DeFi",
            official_website="https://test.com"
        )
        
        result = project.to_dict()
        
        assert result['id'] == "test_001"
        assert result['name'] == "Test Project"
        assert result['category'] == "DeFi"
        assert result['official_website'] == "https://test.com"
        assert result['discovered_at'] == "2024-01-15T10:30:00"
    
    def test_dedup_key_generation(self):
        """測試去重鍵生成"""
        project1 = ProjectDiscovery(
            id="test_001",
            name="Test Project",
            description="A test project",
            confidence_score=0.85,
            discovered_at=datetime.now(),
            official_website="https://test.com"
        )
        
        project2 = ProjectDiscovery(
            id="test_002",
            name="TEST PROJECT",  # 大小寫不同
            description="Different description",
            confidence_score=0.75,
            discovered_at=datetime.now(),
            official_website="HTTPS://TEST.COM"  # 大小寫不同
        )
        
        # 應該產生相同的去重鍵
        assert project1.get_dedup_key() == project2.get_dedup_key()
    
    def test_content_hash(self):
        """測試內容雜湊"""
        project1 = ProjectDiscovery(
            id="test_001",
            name="Test Project",
            description="A test project",
            confidence_score=0.85,
            discovered_at=datetime.now(),
            category="DeFi"
        )
        
        project2 = ProjectDiscovery(
            id="test_002",
            name="Test Project",
            description="A test project", 
            confidence_score=0.75,  # 不同信心度
            discovered_at=datetime.now(),
            category="DeFi"
        )
        
        # 相同內容應該產生相同雜湊
        assert project1.get_content_hash() == project2.get_content_hash()


class TestExportConfig:
    """ExportConfig 測試"""
    
    def test_default_config(self):
        """測試預設配置"""
        config = ExportConfig()
        
        assert config.output_formats == ['csv', 'json']
        assert config.enable_deduplication is True
        assert config.similarity_threshold == 0.8
        assert config.min_confidence_score == 0.0
    
    def test_config_validation(self):
        """測試配置驗證"""
        # 無效相似度閾值應被修正
        config = ExportConfig(similarity_threshold=1.5)
        assert config.similarity_threshold == 0.8
        
        config = ExportConfig(similarity_threshold=-0.1)
        assert config.similarity_threshold == 0.8
        
        # 無效信心度應被修正
        config = ExportConfig(min_confidence_score=-0.5)
        assert config.min_confidence_score == 0.0


class TestProjectDeduplicator:
    """ProjectDeduplicator 測試"""
    
    def test_url_deduplication(self):
        """測試 URL 去重"""
        config = ExportConfig(url_dedup_enabled=True)
        deduplicator = ProjectDeduplicator(config)
        
        projects = [
            ProjectDiscovery(
                id="test_001", name="Project A", description="Desc A",
                confidence_score=0.8, discovered_at=datetime.now(),
                official_website="https://test.com"
            ),
            ProjectDiscovery(
                id="test_002", name="Project B", description="Desc B", 
                confidence_score=0.7, discovered_at=datetime.now(),
                official_website="https://test.com"  # 相同 URL
            )
        ]
        
        unique_projects = deduplicator.deduplicate_projects(projects)
        
        assert len(unique_projects) == 1
        assert unique_projects[0].id == "test_001"  # 保留第一個
        assert deduplicator.stats.url_duplicates_removed == 1
    
    def test_name_deduplication(self):
        """測試名稱去重"""
        config = ExportConfig(name_dedup_enabled=True)
        deduplicator = ProjectDeduplicator(config)
        
        projects = [
            ProjectDiscovery(
                id="test_001", name="Test Project", description="Desc A",
                confidence_score=0.8, discovered_at=datetime.now()
            ),
            ProjectDiscovery(
                id="test_002", name="TEST PROJECT", description="Desc B",  # 大小寫不同
                confidence_score=0.7, discovered_at=datetime.now()
            )
        ]
        
        unique_projects = deduplicator.deduplicate_projects(projects)
        
        assert len(unique_projects) == 1
        assert deduplicator.stats.name_duplicates_removed == 1
    
    def test_similarity_deduplication(self):
        """測試相似度去重"""
        config = ExportConfig(similarity_threshold=0.8)
        deduplicator = ProjectDeduplicator(config)
        
        projects = [
            ProjectDiscovery(
                id="test_001", name="DeFi Protocol", description="New DeFi lending protocol",
                confidence_score=0.9, discovered_at=datetime.now()
            ),
            ProjectDiscovery(
                id="test_002", name="DeFi Protocol Plus", description="New DeFi lending protocol with features",
                confidence_score=0.8, discovered_at=datetime.now()
            )
        ]
        
        unique_projects = deduplicator.deduplicate_projects(projects)
        
        assert len(unique_projects) == 1
        assert deduplicator.stats.similarity_duplicates_removed == 1
    
    def test_no_deduplication(self):
        """測試停用去重"""
        config = ExportConfig(enable_deduplication=False)
        deduplicator = ProjectDeduplicator(config)
        
        projects = [
            ProjectDiscovery(
                id="test_001", name="Project A", description="Desc A",
                confidence_score=0.8, discovered_at=datetime.now(),
                official_website="https://test.com"
            ),
            ProjectDiscovery(
                id="test_002", name="Project A", description="Desc A",
                confidence_score=0.7, discovered_at=datetime.now(),
                official_website="https://test.com"
            )
        ]
        
        unique_projects = deduplicator.deduplicate_projects(projects)
        
        assert len(unique_projects) == 2  # 不去重


class TestCSVExporter:
    """CSVExporter 測試"""
    
    def test_csv_export(self):
        """測試 CSV 匯出"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = ExportConfig(
                output_directory=Path(temp_dir),
                output_formats=['csv'],
                enable_deduplication=False
            )
            exporter = CSVExporter(config)
            
            projects = [
                ProjectDiscovery(
                    id="test_001",
                    name="Test Project",
                    description="A test project",
                    confidence_score=0.85,
                    discovered_at=datetime(2024, 1, 15, 10, 30),
                    category="DeFi",
                    official_website="https://test.com"
                )
            ]
            
            output_path = exporter.export_projects(projects)
            
            # 驗證檔案存在
            assert output_path.exists()
            assert output_path.suffix == '.csv'
            
            # 驗證內容
            with open(output_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.reader(f)
                headers = next(reader)
                row = next(reader)
                
                assert 'ID' in headers
                assert '項目名稱' in headers
                assert row[0] == "test_001"  # ID
                assert row[1] == "Test Project"  # 項目名稱


class TestJSONExporter:
    """JSONExporter 測試"""
    
    def test_json_export(self):
        """測試 JSON 匯出"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = ExportConfig(
                output_directory=Path(temp_dir),
                output_formats=['json'],
                enable_deduplication=False
            )
            exporter = JSONExporter(config)
            
            projects = [
                ProjectDiscovery(
                    id="test_001",
                    name="Test Project",
                    description="A test project",
                    confidence_score=0.85,
                    discovered_at=datetime(2024, 1, 15, 10, 30),
                    category="DeFi"
                )
            ]
            
            output_path = exporter.export_projects(projects)
            
            # 驗證檔案存在
            assert output_path.exists()
            assert output_path.suffix == '.json'
            
            # 驗證內容
            with open(output_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                assert 'metadata' in data
                assert 'projects' in data
                assert len(data['projects']) == 1
                assert data['projects'][0]['name'] == "Test Project"


class TestJSONLExporter:
    """JSONLExporter 測試"""
    
    def test_jsonl_export(self):
        """測試 JSONL 匯出"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = ExportConfig(
                output_directory=Path(temp_dir),
                output_formats=['jsonl'],
                enable_deduplication=False
            )
            exporter = JSONLExporter(config)
            
            projects = [
                ProjectDiscovery(
                    id="test_001",
                    name="Test Project",
                    description="A test project",
                    confidence_score=0.85,
                    discovered_at=datetime(2024, 1, 15, 10, 30)
                )
            ]
            
            output_path = exporter.export_projects(projects)
            
            # 驗證檔案存在
            assert output_path.exists()
            assert output_path.suffix == '.jsonl'
            
            # 驗證內容
            with open(output_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                
                assert len(lines) == 2  # metadata + 1 project
                
                # 第一行是元資料
                metadata = json.loads(lines[0])
                assert '_metadata' in metadata
                
                # 第二行是項目資料
                project_data = json.loads(lines[1])
                assert project_data['name'] == "Test Project"


class TestExportManager:
    """ExportManager 測試"""
    
    def test_multi_format_export(self):
        """測試多格式匯出"""
        with tempfile.TemporaryDirectory() as temp_dir:
            config = ExportConfig(
                output_directory=Path(temp_dir),
                output_formats=['csv', 'json'],
                enable_deduplication=False
            )
            manager = ExportManager(config)
            
            projects = [
                ProjectDiscovery(
                    id="test_001",
                    name="Test Project",
                    description="A test project",
                    confidence_score=0.85,
                    discovered_at=datetime.now()
                )
            ]
            
            output_paths = manager.export_all_formats(projects)
            
            assert 'csv' in output_paths
            assert 'json' in output_paths
            assert output_paths['csv'].exists()
            assert output_paths['json'].exists()
    
    def test_supported_formats(self):
        """測試支援格式"""
        config = ExportConfig()
        manager = ExportManager(config)
        
        formats = manager.get_supported_formats()
        
        assert 'csv' in formats
        assert 'json' in formats
        assert 'jsonl' in formats


class TestConvenienceFunctions:
    """便利函數測試"""
    
    def test_create_export_manager_default(self):
        """測試預設匯出管理器創建"""
        manager = create_export_manager()
        
        assert isinstance(manager, ExportManager)
        assert manager.config.output_formats == ['csv', 'json']
        assert manager.config.enable_deduplication is True
    
    def test_create_export_manager_custom(self):
        """測試自訂匯出管理器"""
        with tempfile.TemporaryDirectory() as temp_dir:
            manager = create_export_manager(
                output_formats=['jsonl'],
                output_directory=temp_dir,
                enable_deduplication=False,
                min_confidence_score=0.7
            )
            
            assert manager.config.output_formats == ['jsonl']
            assert manager.config.enable_deduplication is False
            assert manager.config.min_confidence_score == 0.7


class TestIntegration:
    """整合測試"""
    
    def test_full_export_pipeline(self):
        """測試完整匯出流程"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # 建立測試項目（包含重複）
            projects = [
                ProjectDiscovery(
                    id="test_001", name="DeFi Protocol", description="New lending protocol",
                    confidence_score=0.9, discovered_at=datetime.now(),
                    official_website="https://defi.com", category="DeFi"
                ),
                ProjectDiscovery(
                    id="test_002", name="DeFi Protocol", description="New lending protocol",
                    confidence_score=0.8, discovered_at=datetime.now(),
                    official_website="https://defi.com", category="DeFi"  # 完全重複
                ),
                ProjectDiscovery(
                    id="test_003", name="Gaming Token", description="New gaming platform",
                    confidence_score=0.6, discovered_at=datetime.now(),  # 低信心度
                    category="Gaming"
                ),
                ProjectDiscovery(
                    id="test_004", name="NFT Marketplace", description="Decentralized NFT platform",
                    confidence_score=0.85, discovered_at=datetime.now(),
                    category="NFT"
                )
            ]
            
            # 建立管理器（啟用去重，最低信心度 0.7）
            manager = create_export_manager(
                output_formats=['csv', 'json'],
                output_directory=temp_dir,
                enable_deduplication=True,
                min_confidence_score=0.7
            )
            
            # 執行匯出
            output_paths = manager.export_all_formats(projects)
            
            # 驗證結果
            assert len(output_paths) == 2
            assert output_paths['csv'].exists()
            assert output_paths['json'].exists()
            
            # 驗證 JSON 內容（應該只有 2 個項目：去重後的 DeFi + NFT，Gaming 被信心度過濾）
            with open(output_paths['json'], 'r', encoding='utf-8') as f:
                data = json.load(f)
                
                assert len(data['projects']) == 2
                
                # 檢查去重統計（使用正確的屬性名稱）
                dedup_stats = data['metadata']['deduplication_stats']
                total_removed = (dedup_stats['url_duplicates_removed'] + 
                               dedup_stats['name_duplicates_removed'] + 
                               dedup_stats['similarity_duplicates_removed'])
                assert total_removed >= 1
                
                # 驗證項目按信心度排序
                projects_data = data['projects']
                assert projects_data[0]['confidence_score'] >= projects_data[1]['confidence_score']


if __name__ == "__main__":
    pytest.main([__file__])