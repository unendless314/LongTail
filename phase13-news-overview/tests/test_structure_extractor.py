# tests/test_structure_extractor.py - 結構提取器測試

import pytest
import tempfile
from pathlib import Path

from src.structure_extractor import StructureExtractor
from src.data_types import SystemConfig, ProcessingStatus
from src.config import ConfigManager


class TestStructureExtractor:
    """結構提取器測試類"""

    @pytest.fixture
    def sample_config(self):
        """創建測試用配置"""
        return SystemConfig(
            llm_model="gpt-4o-mini",
            llm_temperature=0.7,
            llm_max_tokens=1000,
            llm_timeout=180,
            extract_only=False,
            generate_csv=False,
            required_fields=["summary", "keywords"],
            input_dir="test_input",
            output_dir="test_output",
            prompt_template="test_prompt.txt",
            report_filename="test_report.md",
            overview_filename="test_overview.json"
        )

    @pytest.fixture
    def extractor(self, sample_config):
        """創建結構提取器實例"""
        return StructureExtractor(sample_config)

    def test_extract_id_from_filename(self, extractor):
        """測試從檔名提取 ID"""
        test_cases = [
            ("001_test.md", 1),
            ("1297_dForce.md", 1297),
            ("123456_long_title.md", 123456),
            ("0_zero.md", 0),
            ("invalid_name.md", None),
            ("_no_id.md", None),
            ("abc123_not_start.md", None)
        ]

        for filename, expected_id in test_cases:
            result = extractor._extract_id_from_filename(filename)
            assert result == expected_id, f"Failed for {filename}, expected {expected_id}, got {result}"

    def test_extract_title_from_filename(self, extractor):
        """測試從檔名提取標題"""
        test_cases = [
            ("001_Bitcoin_breaks_100K.md", "Bitcoin breaks 100K"),
            ("1297_dForce-Launches-the-First-RWA-Market.md", "dForce Launches the First RWA Market"),
            ("8268_OpenSea-Pledges-1-Million.md", "OpenSea Pledges 1 Million"),
            ("123_Simple_Title.md", "Simple Title"),
            ("999_.md", "999_"),  # 修正邊界情況：如果 ID 後只有底線且沒有標題，應該返回原檔名
            ("invalid.md", "invalid")  # 無 ID 的情況
        ]

        for filename, expected_title in test_cases:
            result = extractor._extract_title_from_filename(filename)
            assert result == expected_title, f"Failed for {filename}, expected '{expected_title}', got '{result}'"

    def test_extract_headings(self, extractor):
        """測試提取 markdown 標題"""
        markdown_content = """# Main Title

Some content here.

## Section 1

Content for section 1.

### Subsection 1.1

More content.

## Section 2

Final content.

#### Deep Section

# Another Main Title
"""

        headings = extractor._extract_headings(markdown_content)

        expected_headings = [
            "H1: Main Title",
            "H2: Section 1",
            "H3: Subsection 1.1",
            "H2: Section 2",
            "H4: Deep Section",
            "H1: Another Main Title"
        ]

        assert headings == expected_headings

    def test_extract_headings_empty(self, extractor):
        """測試空內容的標題提取"""
        markdown_content = "No headings here, just plain text."
        headings = extractor._extract_headings(markdown_content)
        assert headings == []

    def test_extract_single_with_valid_frontmatter(self, extractor, sample_config):
        """測試提取包含有效 YAML front matter 的文件"""
        with tempfile.TemporaryDirectory() as temp_dir:
            # 創建測試文件
            test_file = Path(temp_dir) / "1297_Test_Article.md"
            test_content = """---
summary: "這是一個測試文章摘要"
keywords: ["test", "article", "example"]
author: "Test Author"
difficulty_level: "beginner"
---

# Test Article

## Introduction

This is a test article.

## Conclusion

End of test.
"""
            test_file.write_text(test_content, encoding='utf-8')

            # 測試提取
            article = extractor.extract_single(test_file)

            assert article is not None
            assert article.id == 1297
            assert article.title == "Test Article"
            assert article.summary == "這是一個測試文章摘要"
            assert article.keywords == ["test", "article", "example"]
            assert article.metadata["author"] == "Test Author"
            assert article.metadata["difficulty_level"] == "beginner"
            assert len(article.headings) == 3  # H1 + 2 H2s
            assert article.status == ProcessingStatus.SUCCESS

    def test_extract_single_missing_frontmatter(self, extractor):
        """測試缺少 YAML front matter 的文件"""
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "1297_No_Frontmatter.md"
            test_content = """# Article Without Frontmatter

This article has no YAML front matter.
"""
            test_file.write_text(test_content, encoding='utf-8')

            # 測試提取
            article = extractor.extract_single(test_file)

            # 應該返回 None（因為沒有 front matter）
            assert article is None

            # 檢查跳過統計
            stats = extractor.get_stats()
            assert stats.failed_count == 0
            assert stats.skipped_count == 1
            # 沒有 YAML front matter 的文件應該被跳過
            assert len(stats.errors) == 0

    def test_extract_single_missing_required_fields(self, extractor):
        """測試缺少必需欄位的文件"""
        with tempfile.TemporaryDirectory() as temp_dir:
            test_file = Path(temp_dir) / "1297_Missing_Fields.md"
            test_content = """---
summary: "有摘要但沒有關鍵詞"
author: "Test Author"
---

# Test Article

Content here.
"""
            test_file.write_text(test_content, encoding='utf-8')

            # 重置統計
            extractor.reset_stats()

            # 測試提取
            article = extractor.extract_single(test_file)

            # 應該返回 None（因為缺少 keywords）
            assert article is None

            # 檢查跳過統計
            stats = extractor.get_stats()
            assert stats.failed_count == 0
            assert stats.skipped_count == 1
            # 缺少必需欄位的文件應該被跳過
            assert len(stats.errors) == 0


if __name__ == "__main__":
    pytest.main([__file__])