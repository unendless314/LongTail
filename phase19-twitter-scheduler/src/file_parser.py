"""
Twitter 自動排程發文系統 - 檔案解析模組

功能：
- CSV/JSON 檔案解析
- 資料格式驗證
- 檔案掃描與分組
- 支援依 config.yaml 的 input_format 過濾檔案類型
"""

import os
import json
import pandas as pd
from typing import Dict, List, Any, Optional, Union
from datetime import datetime
import logging

from .config import Config, ConfigError


class FileParseError(Exception):
    """檔案解析相關錯誤"""
    pass


class FileParser:
    """檔案解析器"""

    def __init__(self, config: Config):
        """
        初始化檔案解析器

        Args:
            config: 配置物件
        """
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 取得路徑配置
        self.paths = config.get_paths()
        self.csv_path = self.paths.get('posts_csv', 'posts/csv')
        self.json_path = self.paths.get('posts_json', 'posts/json')
        self.images_path = self.paths.get('images', 'images')

        # 取得支援的檔案格式
        self.supported_extensions = config.get_supported_extensions()

    def parse_csv(self, file_path: str) -> List[Dict[str, str]]:
        """
        解析 CSV 檔案

        Args:
            file_path: CSV 檔案路徑

        Returns:
            List[Dict]: 推文資料列表

        Raises:
            FileParseError: 檔案解析錯誤
        """
        try:
            # 讀取 CSV 檔案
            df = pd.read_csv(file_path, encoding='utf-8')

            # 檢查必要欄位
            required_columns = ['content']
            missing_columns = [col for col in required_columns if col not in df.columns]
            if missing_columns:
                raise FileParseError(f"CSV 檔案缺少必要欄位: {missing_columns}")

            # 確保所有欄位都存在，沒有的話設為空字串
            if 'image' not in df.columns:
                df['image'] = ''
            if 'time' not in df.columns:
                df['time'] = ''

            # 轉換為字典列表
            posts = []
            validation_errors = []

            for idx, row in df.iterrows():
                post = {
                    'content': str(row['content']).strip(),
                    'image': str(row['image']).strip() if pd.notna(row['image']) else '',
                    'time': str(row['time']).strip() if pd.notna(row['time']) else ''
                }

                # 驗證資料，收集所有錯誤
                is_valid, error_msg = self.validate_post_data(post, file_path, idx + 1)
                if not is_valid:
                    validation_errors.append(error_msg)
                else:
                    posts.append(post)

            # 如果有任何驗證錯誤，拋出異常拒絕整個檔案
            if validation_errors:
                error_summary = "\n  - ".join(validation_errors)
                raise FileParseError(
                    f"CSV 檔案包含不符合標準的推文，整個檔案被跳過: {file_path}\n"
                    f"  - {error_summary}"
                )

            if not posts:
                raise FileParseError(f"CSV 檔案沒有有效的推文資料: {file_path}")

            self.logger.info(f"✅ CSV 檔案解析完成: {file_path} ({len(posts)} 則推文)")
            return posts

        except pd.errors.EmptyDataError:
            raise FileParseError(f"CSV 檔案是空的: {file_path}")
        except pd.errors.ParserError as e:
            raise FileParseError(f"CSV 檔案格式錯誤: {file_path} - {e}")
        except Exception as e:
            raise FileParseError(f"解析 CSV 檔案時發生錯誤: {file_path} - {e}")

    def parse_json(self, file_path: str) -> List[Dict[str, str]]:
        """
        解析 JSON 檔案

        Args:
            file_path: JSON 檔案路徑

        Returns:
            List[Dict]: 推文資料列表

        Raises:
            FileParseError: 檔案解析錯誤
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)

            # 確保資料是列表格式
            if isinstance(data, dict):
                # 如果是單個物件，轉換為列表
                data = [data]
            elif not isinstance(data, list):
                raise FileParseError(f"JSON 檔案格式錯誤，應為物件或陣列: {file_path}")

            # 處理每個推文資料
            posts = []
            validation_errors = []

            for i, item in enumerate(data):
                if not isinstance(item, dict):
                    validation_errors.append(f"第 {i+1} 個項目不是物件")
                    continue

                post = {
                    'content': str(item.get('content', '')).strip(),
                    'image': str(item.get('image', '')).strip(),
                    'time': str(item.get('time', '')).strip()
                }

                # 驗證資料，收集所有錯誤
                is_valid, error_msg = self.validate_post_data(post, file_path, i + 1)
                if not is_valid:
                    validation_errors.append(error_msg)
                else:
                    posts.append(post)

            # 如果有任何驗證錯誤，拋出異常拒絕整個檔案
            if validation_errors:
                error_summary = "\n  - ".join(validation_errors)
                raise FileParseError(
                    f"JSON 檔案包含不符合標準的推文，整個檔案被跳過: {file_path}\n"
                    f"  - {error_summary}"
                )

            if not posts:
                raise FileParseError(f"JSON 檔案沒有有效的推文資料: {file_path}")

            self.logger.info(f"✅ JSON 檔案解析完成: {file_path} ({len(posts)} 則推文)")
            return posts

        except json.JSONDecodeError as e:
            raise FileParseError(f"JSON 檔案格式錯誤: {file_path} - {e}")
        except Exception as e:
            raise FileParseError(f"解析 JSON 檔案時發生錯誤: {file_path} - {e}")

    def validate_post_data(self, post: Dict[str, str], file_path: str, item_index: Optional[int] = None) -> tuple[bool, str]:
        """
        驗證單則推文資料

        Args:
            post: 推文資料
            file_path: 檔案路徑
            item_index: 項目索引（用於錯誤訊息）

        Returns:
            tuple[bool, str]: (驗證是否通過, 錯誤訊息)
        """
        try:
            error_location = f"第 {item_index} 個項目" if item_index else "某個項目"

            # 檢查必要欄位
            if not post.get('content'):
                return False, f"{error_location}: 推文內容為空"

            # 檢查推文長度（Twitter 限制）
            content_length = len(post['content'])
            if content_length > 280:
                return False, f"{error_location}: 推文內容超過 280 字元 ({content_length} 字)"

            # 檢查圖片檔案存在性（如果有指定）
            if post.get('image'):
                image_path = os.path.join(self.images_path, post['image'])
                if not os.path.exists(image_path):
                    self.logger.warning(f"⚠️  圖片檔案不存在 ({post['image']})，將以純文字發文: {error_location}")
                    # 不阻止發文，只是將圖片設為空
                    post['image'] = ''

            # 檢查時間格式（如果有指定）
            if post.get('time'):
                if not self.validate_time_format(post['time']):
                    self.logger.warning(f"⚠️  時間格式錯誤 ({post['time']})，將立即發文: {error_location}")
                    # 不阻止發文，只是清空時間
                    post['time'] = ''

            return True, ""

        except Exception as e:
            error_location = f"第 {item_index} 個項目" if item_index else "某個項目"
            return False, f"{error_location}: 驗證時發生錯誤 - {e}"

    def validate_time_format(self, time_str: str) -> bool:
        """
        驗證時間格式

        Args:
            time_str: 時間字串

        Returns:
            bool: 格式是否正確
        """
        if not time_str.strip():
            return True  # 空字串是有效的（表示立即發文）

        # 支援的時間格式
        time_formats = [
            '%Y-%m-%dT%H:%M:%S',  # ISO 8601: 2024-01-01T10:00:00
            '%Y-%m-%d %H:%M:%S',  # 2024-01-01 10:00:00
            '%Y-%m-%d %H:%M',     # 2024-01-01 10:00
            '%Y-%m-%d',           # 2024-01-01 (預設 00:00:00)
        ]

        for fmt in time_formats:
            try:
                datetime.strptime(time_str.strip(), fmt)
                return True
            except ValueError:
                continue

        return False

    def scan_files(self, directory: str, extensions: List[str]) -> List[str]:
        """
        掃描目錄中的指定檔案類型

        Args:
            directory: 目錄路徑
            extensions: 副檔名列表

        Returns:
            List[str]: 檔案路徑列表
        """
        if not os.path.exists(directory):
            self.logger.warning(f"目錄不存在: {directory}")
            return []

        files = []
        try:
            for file_name in os.listdir(directory):
                file_path = os.path.join(directory, file_name)

                # 檢查是否為檔案且副檔名符合
                if os.path.isfile(file_path):
                    _, ext = os.path.splitext(file_name)
                    if ext.lower() in extensions:
                        files.append(file_path)

            # 按檔名排序
            files.sort()
            return files

        except Exception as e:
            self.logger.error(f"掃描目錄時發生錯誤: {directory} - {e}")
            return []

    def scan_and_parse_all(self) -> Dict[str, List[Dict[str, str]]]:
        """
        掃描並解析所有檔案

        Returns:
            Dict[str, List[Dict]]: 檔案分組結構
            {
                "file1.csv": [{"content": "...", "image": "...", "time": "..."}],
                "file2.json": [{"content": "...", "image": "...", "time": "..."}]
            }

        Raises:
            FileParseError: 掃描或解析錯誤
        """
        self.logger.info("開始掃描和解析檔案...")

        file_plans = {}
        total_files = 0
        total_posts = 0

        # 根據 input_format 決定要掃描的目錄和檔案類型
        input_format = self.config.get_input_format()

        if input_format in ['csv', 'both']:
            # 掃描 CSV 檔案
            csv_files = self.scan_files(self.csv_path, ['.csv'])
            for file_path in csv_files:
                try:
                    posts = self.parse_csv(file_path)
                    file_name = os.path.basename(file_path)
                    file_plans[file_name] = posts
                    total_files += 1
                    total_posts += len(posts)
                except FileParseError as e:
                    self.logger.error(f"解析 CSV 檔案失敗: {e}")

        if input_format in ['json', 'both']:
            # 掃描 JSON 檔案
            json_files = self.scan_files(self.json_path, ['.json'])
            for file_path in json_files:
                try:
                    posts = self.parse_json(file_path)
                    file_name = os.path.basename(file_path)
                    file_plans[file_name] = posts
                    total_files += 1
                    total_posts += len(posts)
                except FileParseError as e:
                    self.logger.error(f"解析 JSON 檔案失敗: {e}")

        # 檢查是否有檔案可處理
        if not file_plans:
            self.logger.info(
                f"沒有找到可處理的檔案\\n"
                f"檢查路徑: CSV={self.csv_path}, JSON={self.json_path}\\n"
                f"支援格式: {input_format} ({self.supported_extensions})"
            )
            return {}  # 返回空字典，讓調用方優雅處理

        self.logger.info(f"檔案掃描完成: {total_files} 個檔案, {total_posts} 則推文")
        return file_plans

    def get_file_full_path(self, file_name: str) -> Optional[str]:
        """
        根據檔名取得完整路徑

        Args:
            file_name: 檔案名稱

        Returns:
            Optional[str]: 完整檔案路徑，找不到則返回 None
        """
        # 檢查 CSV 目錄
        csv_path = os.path.join(self.csv_path, file_name)
        if os.path.exists(csv_path):
            return csv_path

        # 檢查 JSON 目錄
        json_path = os.path.join(self.json_path, file_name)
        if os.path.exists(json_path):
            return json_path

        return None

    def __str__(self) -> str:
        """字串表示"""
        return f"FileParser(format={self.config.get_input_format()}, extensions={self.supported_extensions})"


if __name__ == "__main__":
    # 測試檔案解析器
    try:
        from .config import load_config

        config = load_config()
        parser = FileParser(config)

        print("✅ 檔案解析器初始化成功")
        print(f"支援格式: {config.get_input_format()}")
        print(f"支援副檔名: {parser.supported_extensions}")

        # 測試掃描檔案
        file_plans = parser.scan_and_parse_all()
        print(f"✅ 掃描到 {len(file_plans)} 個檔案")

        for file_name, posts in file_plans.items():
            print(f"📄 {file_name}: {len(posts)} 則推文")

    except Exception as e:
        print(f"❌ 測試失敗: {e}")