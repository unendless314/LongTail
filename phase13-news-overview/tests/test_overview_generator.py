# tests/test_overview_generator.py - 總覽生成器測試

import pytest
import json
import tempfile
from pathlib import Path

from src.overview_generator import OverviewGenerator
from src.data_types import (
    ArticleData, ProcessingStats, SystemConfig,
    ProcessingStatus, ProcessingError
)


class TestOverviewGenerator:
    """總覽生成器測試類"""

    @pytest.fixture
    def sample_config(self):
        """創建測試用配置"""
        return SystemConfig(
            llm_model="gpt-4o-mini",
            llm_temperature=0.7,
            llm_max_tokens=1000,
            llm_timeout=180,
            extract_only=False,
            generate_csv=True,
            required_fields=["summary", "keywords"],
            input_dir="test_input",
            output_dir="test_output",
            prompt_template="test_prompt.txt",
            report_filename="test_report.md",
            overview_filename="overview.json",
            overview_csv_filename="overview.csv"
        )

    @pytest.fixture
    def generator(self, sample_config):
        """創建總覽生成器實例"""
        return OverviewGenerator(sample_config)

    @pytest.fixture
    def sample_articles(self):
        """創建測試用文章數據"""
        return [
            ArticleData(
                id=1297,
                title="dForce Launches RWA Market",
                summary="dForce 推出專注於大中華區資產的首個 RWA 市場",
                keywords=["dForce", "RWA", "DeFi"],
                metadata={
                    "reflection_question": "RWA 市場如何改變 DeFi？",
                    "difficulty_level": "intermediate",
                    "author": "Test Author"
                },
                headings=["H1: Main Title", "H2: Section 1", "H2: Section 2"],
                filename="1297_dForce.md",
                status=ProcessingStatus.SUCCESS
            ),
            ArticleData(
                id=8268,
                title="OpenSea NFT Reserve",
                summary="OpenSea 承諾投入資金支持 NFT 儲備",
                keywords=["OpenSea", "NFT", "reserve"],
                metadata={
                    "reflection_question": "NFT 市場復甦的關鍵？",
                    "category": "market-news"
                },
                headings=["H1: OpenSea News", "H2: Background"],
                filename="8268_OpenSea.md",
                status=ProcessingStatus.SUCCESS
            )
        ]

    @pytest.fixture
    def sample_stats(self):
        """創建測試用統計數據"""
        stats = ProcessingStats()
        stats.add_success()
        stats.add_success()
        error = ProcessingError(
            filename="error.md",
            error_type="yaml_missing",
            error_message="Missing YAML"
        )
        stats.add_error(error)
        return stats

    def test_convert_article_to_dict(self, generator, sample_articles):
        """測試文章轉換為字典格式"""
        article = sample_articles[0]
        result = generator._convert_article_to_dict(article)

        expected = {
            "id": 1297,
            "title": "dForce Launches RWA Market",
            "summary": "dForce 推出專注於大中華區資產的首個 RWA 市場",
            "keywords": ["dForce", "RWA", "DeFi"],
            "metadata": {
                "reflection_question": "RWA 市場如何改變 DeFi？",
                "difficulty_level": "intermediate",
                "author": "Test Author"
            },
            "headings": ["H1: Main Title", "H2: Section 1", "H2: Section 2"]
        }

        assert result == expected

    def test_generate(self, generator, sample_articles, sample_stats):
        """測試生成總覽數據"""
        overview = generator.generate(sample_articles, sample_stats)

        assert overview.total_count == 2
        assert len(overview.articles) == 2
        assert overview.processing_stats == sample_stats
        assert overview.generated_at is not None

        # 檢查第一篇文章
        first_article = overview.articles[0]
        assert first_article["id"] == 1297
        assert first_article["title"] == "dForce Launches RWA Market"
        assert "metadata" in first_article

    def test_get_all_metadata_fields(self, generator):
        """測試獲取所有 metadata 欄位"""
        articles = [
            {
                "metadata": {
                    "reflection_question": "Question 1",
                    "difficulty_level": "beginner"
                }
            },
            {
                "metadata": {
                    "difficulty_level": "advanced",
                    "category": "tech",
                    "author": "John"
                }
            }
        ]

        fields = generator._get_all_metadata_fields(articles)
        expected_fields = {"reflection_question", "difficulty_level", "category", "author"}

        assert fields == expected_fields

    def test_get_field_display_name(self, generator):
        """測試欄位顯示名稱映射"""
        test_cases = [
            ("reflection_question", "反思問題"),
            ("difficulty_level", "難度等級"),
            ("unknown_field", "unknown_field")
        ]

        for field_name, expected_display_name in test_cases:
            result = generator._get_field_display_name(field_name)
            assert result == expected_display_name

    def test_create_csv_row(self, generator):
        """測試創建 CSV 行數據"""
        article = {
            "id": 1297,
            "title": "Test Article",
            "summary": "Test summary",
            "keywords": ["test", "article"],
            "headings": ["H1: Main", "H2: Sub"],
            "metadata": {
                "reflection_question": "Test question?",
                "difficulty_level": "beginner"
            }
        }

        all_metadata_fields = {"difficulty_level", "reflection_question"}
        row = generator._create_csv_row(article, all_metadata_fields)

        expected_row = [
            "1297",
            "Test Article",
            "Test summary",
            "test,article",
            "H1: Main|H2: Sub",
            "beginner",      # difficulty_level (sorted first)
            "Test question?" # reflection_question
        ]

        assert row == expected_row

    def test_generate_timestamp_filename(self, generator):
        """測試生成帶時間戳的檔名"""
        result = generator.generate_timestamp_filename("overview.json")

        # 檢查格式：YYYYMMDD_overview.json
        assert len(result) == len("20241216_overview.json")
        assert result.endswith("_overview.json")
        assert result[:8].isdigit()  # 前8個字符應該是日期數字

    def test_save_json(self, generator, sample_articles, sample_stats):
        """測試保存 JSON 文件"""
        overview = generator.generate(sample_articles, sample_stats)

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_overview.json"

            generator.save_json(overview, output_path)

            # 檢查文件是否存在
            assert output_path.exists()

            # 檢查文件內容
            with open(output_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            assert "articles" in data
            assert len(data["articles"]) == 2
            assert data["articles"][0]["id"] == 1297

    def test_save_csv(self, generator, sample_articles, sample_stats):
        """測試保存 CSV 文件"""
        overview = generator.generate(sample_articles, sample_stats)

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_overview.csv"

            generator.save_csv(overview, output_path)

            # 檢查文件是否存在
            assert output_path.exists()

            # 檢查文件內容
            content = output_path.read_text(encoding='utf-8')
            lines = content.strip().split('\n')

            # 應該有標題行 + 2 行數據
            assert len(lines) == 3

            # 檢查標題行
            header = lines[0]
            assert "ID" in header
            assert "標題" in header
            assert "摘要" in header

    def test_save_all_formats(self, generator, sample_articles, sample_stats):
        """測試保存所有格式"""
        overview = generator.generate(sample_articles, sample_stats)

        with tempfile.TemporaryDirectory() as temp_dir:
            saved_files = generator.save_all_formats(overview, temp_dir)

            # 應該保存了 JSON 和 CSV
            assert "json" in saved_files
            assert "csv" in saved_files

            # 檢查文件存在
            assert saved_files["json"].exists()
            assert saved_files["csv"].exists()


if __name__ == "__main__":
    pytest.main([__file__])