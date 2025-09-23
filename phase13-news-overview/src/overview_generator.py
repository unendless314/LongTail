# src/overview_generator.py - Phase 13 總覽生成器

import json
import csv
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Set, Optional

from .data_types import ArticleData, ProcessingStats, OverviewData, SystemConfig


class OverviewGenerator:
    """
    總覽生成器 - 將結構化數據彙整為 LLM 友好的格式

    主要功能：
    1. 轉換 ArticleData 為標準 JSON 格式
    2. 動態處理 metadata 欄位
    3. 生成 JSON 和可選的 CSV 輸出
    4. 統計信息彙總
    """

    def __init__(self, config: SystemConfig):
        """
        初始化總覽生成器

        Args:
            config: 系統配置對象
        """
        self.config = config

    def generate(self, articles: List[ArticleData], stats: ProcessingStats) -> OverviewData:
        """
        生成總覽數據

        Args:
            articles: 文章數據列表
            stats: 處理統計信息

        Returns:
            OverviewData: 總覽數據對象
        """
        # 轉換為標準格式
        article_dicts = []
        for article in articles:
            article_dict = self._convert_article_to_dict(article)
            article_dicts.append(article_dict)

        # 創建總覽數據
        overview = OverviewData(
            articles=article_dicts,
            generated_at=datetime.now().isoformat(),
            total_count=len(article_dicts),
            processing_stats=stats
        )

        return overview

    def _convert_article_to_dict(self, article: ArticleData) -> Dict[str, Any]:
        """
        將 ArticleData 轉換為字典格式

        根據技術規格，固定結構包括：id, title, summary, keywords, headings
        動態結構放在 metadata 中

        Args:
            article: 文章數據對象

        Returns:
            Dict[str, Any]: 標準格式的文章字典
        """
        return {
            "id": article.id,
            "title": article.title,
            "summary": article.summary,
            "keywords": article.keywords,
            "metadata": article.metadata,  # 動態欄位
            "headings": article.headings
        }

    def save_json(self, overview: OverviewData, output_path: Path):
        """
        保存為 JSON 格式

        Args:
            overview: 總覽數據
            output_path: 輸出文件路徑
        """
        try:
            # 確保輸出目錄存在
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # 準備輸出數據（包含 articles 和統計信息）
            output_data = {
                "articles": overview.articles,
                "metadata": {
                    "generated_at": overview.generated_at,
                    "total_count": overview.total_count,
                    "processing_stats": {
                        "total_files": overview.processing_stats.total_files,
                        "success_count": overview.processing_stats.success_count,
                        "failed_count": overview.processing_stats.failed_count,
                        "skipped_count": overview.processing_stats.skipped_count,
                        "success_rate": overview.processing_stats.success_rate
                    }
                }
            }

            # 保存 JSON 文件
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, ensure_ascii=False, indent=2)

            print(f"JSON 總覽已保存到: {output_path}")

        except Exception as e:
            print(f"保存 JSON 文件時發生錯誤: {e}")
            raise

    def save_csv(self, overview: OverviewData, output_path: Path):
        """
        保存為 CSV 格式（人類閱讀用）

        CSV 欄位會根據實際檔案中出現的 metadata 欄位動態決定

        Args:
            overview: 總覽數據
            output_path: 輸出文件路徑
        """
        try:
            if not overview.articles:
                print("沒有文章數據，跳過 CSV 生成")
                return

            # 確保輸出目錄存在
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # 分析所有 metadata 欄位的聯集
            all_metadata_fields = self._get_all_metadata_fields(overview.articles)

            # 定義 CSV 欄位順序
            csv_fields = [
                "ID", "標題", "摘要", "關鍵詞", "標題結構"
            ]

            # 添加動態 metadata 欄位（按字母順序排序以保持一致性）
            for field in sorted(all_metadata_fields):
                # 將 metadata 欄位名轉換為中文顯示名（如果需要的話）
                display_name = self._get_field_display_name(field)
                csv_fields.append(display_name)

            # 寫入 CSV 文件
            with open(output_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)

                # 寫入標題行
                writer.writerow(csv_fields)

                # 寫入數據行
                for article in overview.articles:
                    row = self._create_csv_row(article, all_metadata_fields)
                    writer.writerow(row)

            print(f"CSV 總覽已保存到: {output_path}")

        except Exception as e:
            print(f"保存 CSV 文件時發生錯誤: {e}")
            raise

    def _get_all_metadata_fields(self, articles: List[Dict[str, Any]]) -> Set[str]:
        """
        獲取所有文章中出現的 metadata 欄位聯集

        Args:
            articles: 文章列表

        Returns:
            Set[str]: metadata 欄位名稱集合
        """
        all_fields = set()
        for article in articles:
            metadata = article.get("metadata", {})
            all_fields.update(metadata.keys())
        return all_fields

    def _get_field_display_name(self, field_name: str) -> str:
        """
        獲取欄位的顯示名稱（可以在這裡做中英文映射）

        Args:
            field_name: 原始欄位名稱

        Returns:
            str: 顯示名稱
        """
        # 簡單的映射表，可以根據需要擴展
        field_mapping = {
            "reflection_question": "反思問題",
            "difficulty_level": "難度等級",
            "target_audience": "目標受眾",
            "reading_time": "閱讀時間",
            "author": "作者",
            "category": "分類",
            "tags": "標籤",
            "source": "來源"
        }

        return field_mapping.get(field_name, field_name)

    def _create_csv_row(self, article: Dict[str, Any], all_metadata_fields: Set[str]) -> List[str]:
        """
        創建 CSV 行數據

        Args:
            article: 文章字典
            all_metadata_fields: 所有 metadata 欄位集合

        Returns:
            List[str]: CSV 行數據
        """
        # 基本欄位
        row = [
            str(article["id"]),
            article["title"],
            article["summary"],
            ",".join(article["keywords"]) if article["keywords"] else "",
            "|".join(article["headings"]) if article["headings"] else ""
        ]

        # 添加 metadata 欄位（按 all_metadata_fields 的順序）
        metadata = article.get("metadata", {})
        for field in sorted(all_metadata_fields):
            value = metadata.get(field)
            if value is None:
                row.append("")
            elif isinstance(value, list):
                row.append(",".join(str(v) for v in value))
            else:
                row.append(str(value))

        return row

    def generate_timestamp_filename(self, base_filename: str) -> str:
        """
        生成帶時間戳的檔名

        Args:
            base_filename: 基礎檔名（如 "overview.json"）

        Returns:
            str: 帶時間戳的檔名（如 "20241216_overview.json"）
        """
        timestamp = datetime.now().strftime("%Y%m%d")
        name_parts = base_filename.rsplit('.', 1)
        if len(name_parts) == 2:
            name, ext = name_parts
            return f"{timestamp}_{name}.{ext}"
        else:
            return f"{timestamp}_{base_filename}"

    def save_all_formats(self, overview: OverviewData, output_dir: Optional[str] = None) -> Dict[str, Path]:
        """
        保存所有格式的輸出文件

        Args:
            overview: 總覽數據
            output_dir: 輸出目錄，如果為 None 則使用配置中的預設路徑

        Returns:
            Dict[str, Path]: 保存的文件路徑映射 {"json": path, "csv": path}
        """
        dir_path = Path(output_dir or self.config.output_dir)

        # 生成帶時間戳的檔名
        json_filename = self.generate_timestamp_filename(self.config.overview_filename)
        json_path = dir_path / json_filename

        saved_files = {}

        # 保存 JSON（必需）
        self.save_json(overview, json_path)
        saved_files["json"] = json_path

        # 保存 CSV（可選）
        if self.config.generate_csv and self.config.overview_csv_filename:
            csv_filename = self.generate_timestamp_filename(self.config.overview_csv_filename)
            csv_path = dir_path / csv_filename
            self.save_csv(overview, csv_path)
            saved_files["csv"] = csv_path

        return saved_files

    def print_summary(self, overview: OverviewData):
        """
        打印總覽摘要信息

        Args:
            overview: 總覽數據
        """
        stats = overview.processing_stats
        print("\n=== 總覽生成摘要 ===")
        print(f"成功處理文章: {overview.total_count}")
        print(f"生成時間: {overview.generated_at}")

        if stats:
            print(f"處理統計: {stats.success_count} 成功, {stats.failed_count} 失敗, {stats.total_files} 總計")
            print(f"成功率: {stats.success_rate:.1f}%")

        # 分析 metadata 欄位統計
        if overview.articles:
            all_metadata_fields = self._get_all_metadata_fields(overview.articles)
            if all_metadata_fields:
                print(f"發現的 metadata 欄位: {', '.join(sorted(all_metadata_fields))}")
            else:
                print("未發現額外的 metadata 欄位")