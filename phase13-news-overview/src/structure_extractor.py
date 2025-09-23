# src/structure_extractor.py - Phase 13 結構提取器

import re
import frontmatter
import mistune
from pathlib import Path
from typing import List, Optional, Dict, Any

from .data_types import ArticleData, ProcessingError, ProcessingStats, ProcessingStatus
from .config import SystemConfig


class StructureExtractor:
    """
    結構提取器 - 批量解析 markdown 文件，提取結構化數據

    主要功能：
    1. 檔名解析：從 {數字ID}_{title}.md 提取 ID 和標題
    2. YAML front matter 解析和驗證
    3. Markdown 標題結構提取
    4. 批量處理和錯誤統計
    """

    def __init__(self, config: SystemConfig):
        """
        初始化結構提取器

        Args:
            config: 系統配置對象
        """
        self.config = config
        self.stats = ProcessingStats()

        # 初始化 mistune 解析器（用於提取標題）
        self.markdown_parser = mistune.create_markdown(renderer=None)

    def extract_all(self, input_dir: Optional[str] = None) -> List[ArticleData]:
        """
        批量提取所有文件的結構

        Args:
            input_dir: 輸入目錄路徑，如果為 None 則使用配置中的預設路徑

        Returns:
            List[ArticleData]: 成功解析的文章數據列表
        """
        # 確定輸入目錄
        dir_path = Path(input_dir or self.config.input_dir)

        if not dir_path.exists():
            error = ProcessingError(
                filename=str(dir_path),
                error_type="directory_not_found",
                error_message=f"輸入目錄不存在: {dir_path}"
            )
            self.stats.add_error(error)
            return []

        # 獲取所有 .md 文件
        md_files = list(dir_path.glob("*.md"))

        if not md_files:
            print(f"警告: 在 {dir_path} 中未找到 .md 文件")
            return []

        articles = []

        print(f"開始處理 {len(md_files)} 個文件...")

        for file_path in md_files:
            article = self.extract_single(file_path)
            if article:
                articles.append(article)

            # 實時顯示進度
            self._print_progress()

        print(f"\n處理完成！成功: {self.stats.success_count}, 失敗: {self.stats.failed_count}, 跳過: {self.stats.skipped_count}")

        return articles

    def extract_single(self, file_path: Path) -> Optional[ArticleData]:
        """
        提取單個文件，失敗返回 None

        Args:
            file_path: 文件路徑

        Returns:
            Optional[ArticleData]: 文章數據，失敗時返回 None
        """
        filename = file_path.name

        try:
            # 1. 解析檔名提取 ID 和標題
            article_id = self._extract_id_from_filename(filename)
            title = self._extract_title_from_filename(filename)

            if article_id is None:
                error = ProcessingError(
                    filename=filename,
                    error_type="filename_parse_error",
                    error_message=f"無法從檔名提取 ID: {filename}"
                )
                self.stats.add_error(error)
                return None

            # 2. 讀取文件內容
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
            except UnicodeDecodeError:
                error = ProcessingError(
                    filename=filename,
                    error_type="encoding_error",
                    error_message="文件編碼錯誤，無法以 UTF-8 讀取"
                )
                self.stats.add_error(error)
                return None

            # 3. 解析 YAML front matter
            try:
                post = frontmatter.loads(content)
                metadata = post.metadata
                markdown_content = post.content

                # 檢查是否真的有 YAML front matter
                if not metadata:
                    # 沒有 YAML front matter，跳過該文件
                    self.stats.add_skip()
                    print(f"跳過文件 {filename}: 缺少 YAML front matter")
                    return None

            except Exception as e:
                # YAML 格式錯誤，跳過該文件
                self.stats.add_skip()
                print(f"跳過文件 {filename}: YAML front matter 格式錯誤 - {str(e)}")
                return None

            # 4. 驗證必需欄位
            missing_fields = []
            for required_field in self.config.required_fields:
                if required_field not in metadata:
                    missing_fields.append(required_field)

            if missing_fields:
                # 缺少必需欄位應視為跳過而非錯誤
                self.stats.add_skip()
                print(f"跳過文件 {filename}: 缺少必需欄位 {', '.join(missing_fields)}")
                return None

            # 5. 提取必需欄位和其他 metadata
            summary = metadata.pop('summary', '')
            keywords = metadata.pop('keywords', [])

            # 確保 keywords 是列表
            if isinstance(keywords, str):
                keywords = [k.strip() for k in keywords.split(',')]
            elif not isinstance(keywords, list):
                keywords = []

            # 剩餘欄位作為 metadata
            other_metadata = metadata.copy()

            # 6. 提取標題結構
            headings = self._extract_headings(markdown_content)

            # 7. 創建文章數據對象
            article = ArticleData(
                id=article_id,
                title=title,
                summary=summary,
                keywords=keywords,
                metadata=other_metadata,
                headings=headings,
                filename=filename,
                status=ProcessingStatus.SUCCESS
            )

            self.stats.add_success()
            return article

        except Exception as e:
            # 處理其他未預期錯誤
            error = ProcessingError(
                filename=filename,
                error_type="unexpected_error",
                error_message=f"處理文件時發生錯誤: {str(e)}"
            )
            self.stats.add_error(error)
            return None

    def _extract_id_from_filename(self, filename: str) -> Optional[int]:
        r"""
        從檔名提取 URL ID: 使用正則表達式 r'^(\d+)_' 提取開頭連續數字，轉為整數
        範例：001_title.md → 1, 1297_title.md → 1297, 123456_title.md → 123456

        Args:
            filename: 檔名

        Returns:
            Optional[int]: 提取的 ID，失敗時返回 None
        """
        match = re.match(r'^(\d+)_', filename)
        if match:
            return int(match.group(1))
        return None

    def _extract_title_from_filename(self, filename: str) -> str:
        """
        從檔名提取標題: 001_Bitcoin_breaks_100K.md → Bitcoin breaks 100K

        Args:
            filename: 檔名

        Returns:
            str: 提取的標題，如果提取失敗則返回檔名（不含副檔名）
        """
        # 移除副檔名
        name_without_ext = filename.rsplit('.', 1)[0]

        # 提取標題部分（ID 後面的部分）
        match = re.match(r'^\d+_(.+)', name_without_ext)
        if match:
            title_part = match.group(1)
            # 如果標題部分為空，返回空字符串
            if not title_part:
                return ""
            # 將下劃線和連字號轉為空格
            title = title_part.replace('_', ' ').replace('-', ' ')
            return title

        # 如果提取失敗，返回原始檔名（不含副檔名）
        return name_without_ext

    def _extract_headings(self, markdown_content: str) -> List[str]:
        """
        提取 markdown 標題結構

        Args:
            markdown_content: Markdown 內容

        Returns:
            List[str]: 標題列表，格式如 ["H1: Title", "H2: Subtitle"]
        """
        try:
            headings = []
            lines = markdown_content.split('\n')

            for line in lines:
                line = line.strip()
                if line.startswith('#'):
                    # 計算標題級別
                    level = 0
                    for char in line:
                        if char == '#':
                            level += 1
                        else:
                            break

                    if 1 <= level <= 6:
                        # 提取標題文本
                        title_text = line[level:].strip()
                        if title_text:
                            headings.append(f"H{level}: {title_text}")

            return headings

        except Exception as e:
            # 標題提取失敗不影響整體處理，返回空列表
            print(f"警告: 提取標題時發生錯誤: {e}")
            return []

    def _print_progress(self):
        """實時顯示處理進度"""
        total = self.stats.total_files
        success = self.stats.success_count
        failed = self.stats.failed_count
        skipped = self.stats.skipped_count

        print(f"\r處理中: {success} 成功, {failed} 失敗, {skipped} 跳過, {total} 總計", end='', flush=True)

    def get_stats(self) -> ProcessingStats:
        """
        獲取處理統計信息

        Returns:
            ProcessingStats: 處理統計
        """
        return self.stats

    def reset_stats(self):
        """重置統計信息"""
        self.stats = ProcessingStats()