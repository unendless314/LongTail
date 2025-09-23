"""
Twitter 自動排程發文系統 - 排程邏輯模組

功能：
- 檔案排序與時間管理
- Thread 執行邏輯
- 等待進度顯示
- 錯誤重試機制
- 用戶體驗優化
"""

import os
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import pytz

from .config import Config


class SchedulerError(Exception):
    """排程相關錯誤"""
    pass


class PostExecutor:
    """推文執行器"""

    def __init__(self, twitter_client, config: Config):
        """
        初始化推文執行器

        Args:
            twitter_client: Twitter API 客戶端
            config: 配置物件
        """
        self.twitter_client = twitter_client
        self.config = config
        self.logger = logging.getLogger(__name__)

        # 取得配置
        self.posting_config = config.get_posting_config()
        self.timezone = config.get_timezone()
        self.post_interval = self.posting_config.get('post_interval', 60)

        # 統計資訊
        self.execution_stats = {
            'total_files': 0,
            'total_posts': 0,
            'successful_posts': 0,
            'failed_posts': 0,
            'start_time': None,
            'end_time': None,
            'successful_files': [],  # 成功處理的檔案列表
            'failed_files': []       # 失敗處理的檔案列表
        }

    def execute_file_plans(self, file_plans_dict: Dict[str, List[Dict[str, str]]]) -> Dict[str, Any]:
        """
        按檔案分組執行所有發文計劃

        Args:
            file_plans_dict: 檔案分組結構
            {
                "file1.csv": [{"content": "...", "image": "...", "time": "..."}],
                "file2.json": [{"content": "...", "image": "...", "time": "..."}]
            }

        Returns:
            Dict[str, Any]: 執行結果統計
        """
        self.execution_stats['start_time'] = datetime.now(self.timezone)
        self.execution_stats['total_files'] = len(file_plans_dict)
        self.execution_stats['total_posts'] = sum(len(posts) for posts in file_plans_dict.values())

        self.logger.info(f"開始執行發文計劃: {self.execution_stats['total_files']} 個檔案, {self.execution_stats['total_posts']} 則推文")

        # 1. 顯示執行計劃摘要
        self.display_execution_summary(file_plans_dict)

        # 2. 按檔案排序（統一按時間排序）
        sorted_files = self.sort_files_by_priority(file_plans_dict)

        # 3. 按檔案順序執行
        for file_name, posts_list in sorted_files:
            try:
                self.logger.info(f"\\n📄 開始處理檔案: {file_name}")
                self.execute_single_file_plan(file_name, posts_list)
                self.logger.info(f"✅ 檔案處理完成: {file_name}")
                # 記錄成功處理的檔案
                self.execution_stats['successful_files'].append(file_name)

            except Exception as e:
                self.logger.error(f"❌ 檔案處理失敗: {file_name} - {e}")
                # 記錄失敗的檔案（推文數已在 _execute_* 方法中更新）
                self.execution_stats['failed_files'].append(file_name)

        # 4. 記錄執行完成
        self.execution_stats['end_time'] = datetime.now(self.timezone)
        self._log_execution_summary()

        return self.execution_stats

    def execute_single_file_plan(self, file_name: str, posts_list: List[Dict[str, str]]):
        """
        執行單個檔案的發文計劃

        Args:
            file_name: 檔案名稱
            posts_list: 推文資料列表
        """
        if not posts_list:
            self.logger.warning(f"檔案無推文資料: {file_name}")
            return

        # 判斷是否為 Thread
        is_thread_post = self.is_thread(posts_list)
        post_type = "Thread" if is_thread_post else "單則推文"

        self.logger.info(f"發文類型: {post_type} ({len(posts_list)} 則)")

        # 取得第一則推文的時間（檔案排序依據）
        first_post_time = posts_list[0].get('time', '').strip()

        # 如果有指定時間，等待到該時間
        if first_post_time:
            target_time = self.parse_time_string(first_post_time)
            if target_time:
                time_status = self.check_time_validity(target_time)
                if time_status['is_expired']:
                    self.logger.warning(f"⚠️  指定時間已過期 ({first_post_time})，立即開始發文")
                else:
                    self.logger.info(f"⏰ 等待至指定時間: {first_post_time}")
                    self.wait_for_scheduled_time(target_time)

        # 執行發文
        if is_thread_post:
            self._execute_thread(posts_list)
        else:
            self._execute_single_post(posts_list[0])

    def _execute_single_post(self, post_data: Dict[str, str]):
        """執行單則推文"""
        try:
            result = self.twitter_client.post_single_tweet(
                content=post_data['content'],
                image_path=post_data.get('image')
            )

            if result and result.get('id'):
                self.logger.info(f"✅ 推文發布成功: ID {result['id']}")
                self.execution_stats['successful_posts'] += 1
            else:
                raise Exception("API 回應無推文 ID")

        except Exception as e:
            self.logger.error(f"❌ 推文發布失敗: {e}")
            self.execution_stats['failed_posts'] += 1

            # 執行重試機制
            retry_success = self.retry_failed_post(post_data)

            # 只有在重試也失敗時才重新拋出異常
            if not retry_success:
                self.logger.error(f"❌ 推文發布徹底失敗，重試無效")
                raise
            else:
                self.logger.info(f"✅ 重試成功，推文最終發布成功")

    def _execute_thread(self, posts_list: List[Dict[str, str]]):
        """執行 Thread 發文"""
        self.logger.info(f"🧵 開始 Thread 發文: {len(posts_list)} 則推文")

        # 構建 Thread 資料
        thread_texts = []
        thread_images = []

        for post in posts_list:
            thread_texts.append(post['content'])
            thread_images.append(post.get('image', ''))

        try:
            # 使用 Twitter 客戶端的 Thread 方法
            results = self.twitter_client.post_thread(
                tweets=thread_texts,
                image_paths=thread_images
            )

            # post_thread 現在只在完全成功時才返回結果，部分失敗會拋出異常
            if results:
                # 所有推文都成功發布
                for i, result in enumerate(results):
                    self.logger.info(f"  └─ Thread {i+1}/{len(results)}: ID {result['id']}")
                    self.execution_stats['successful_posts'] += 1
            else:
                raise Exception("Thread 發布無回應")

        except Exception as e:
            self.logger.error(f"❌ Thread 發布失敗: {e}")
            self.execution_stats['failed_posts'] += len(posts_list)
            # 重新拋出異常，讓上層知道檔案處理失敗
            raise

    def is_thread(self, posts_list: List[Dict[str, str]]) -> bool:
        """
        判斷是否為 Thread (多則推文)

        Args:
            posts_list: 推文資料列表

        Returns:
            bool: 是否為 Thread
        """
        return len(posts_list) > 1

    def sort_files_by_priority(self, file_plans_dict: Dict[str, List[Dict[str, str]]]) -> List[Tuple[str, List[Dict[str, str]]]]:
        """
        檔案排序：統一按執行時間排序

        Args:
            file_plans_dict: 檔案分組結構

        Returns:
            List[Tuple]: 排序後的檔案列表
        """
        file_priority_list = []

        for file_name, posts_list in file_plans_dict.items():
            if not posts_list:
                continue

            # 取得第一則推文的時間作為檔案執行時間
            first_post_time = posts_list[0].get('time', '').strip()

            if first_post_time:
                # 有指定時間
                target_time = self.parse_time_string(first_post_time)
                if target_time:
                    file_priority_list.append((target_time, file_name, posts_list))
                else:
                    # 時間格式錯誤，視為立即執行
                    current_time = datetime.now(self.timezone)
                    file_priority_list.append((current_time, file_name, posts_list))
            else:
                # 無指定時間，視為立即執行
                current_time = datetime.now(self.timezone)
                file_priority_list.append((current_time, file_name, posts_list))

        # 按時間排序
        file_priority_list.sort(key=lambda x: x[0])

        # 返回檔案名稱和推文列表
        return [(file_name, posts_list) for _, file_name, posts_list in file_priority_list]

    def check_time_validity(self, target_time: datetime) -> Dict[str, Any]:
        """
        檢查指定時間是否已過期

        Args:
            target_time: 目標時間

        Returns:
            Dict: 時間狀態資訊
        """
        current_time = datetime.now(self.timezone)
        is_expired = target_time <= current_time

        return {
            'is_expired': is_expired,
            'target_time': target_time,
            'current_time': current_time,
            'time_diff': target_time - current_time if not is_expired else timedelta(0)
        }

    def parse_time_string(self, time_str: str) -> Optional[datetime]:
        """
        解析時間字串

        Args:
            time_str: 時間字串

        Returns:
            Optional[datetime]: 解析後的時間物件
        """
        if not time_str.strip():
            return None

        # 支援的時間格式
        time_formats = [
            '%Y-%m-%dT%H:%M:%S',  # ISO 8601: 2024-01-01T10:00:00
            '%Y-%m-%d %H:%M:%S',  # 2024-01-01 10:00:00
            '%Y-%m-%d %H:%M',     # 2024-01-01 10:00
            '%Y-%m-%d',           # 2024-01-01 (預設 00:00:00)
        ]

        for fmt in time_formats:
            try:
                # 解析時間（無時區資訊時假設為本地時區）
                naive_dt = datetime.strptime(time_str.strip(), fmt)
                # 添加時區資訊
                return self.timezone.localize(naive_dt)
            except ValueError:
                continue

        return None

    def display_execution_summary(self, file_plans_dict: Dict[str, List[Dict[str, str]]]):
        """
        顯示執行計劃摘要

        Args:
            file_plans_dict: 檔案分組結構
        """
        self.logger.info("\\n" + "="*50)
        self.logger.info("📋 執行計劃摘要")
        self.logger.info("="*50)

        # 統計資訊
        total_files = len(file_plans_dict)
        total_posts = sum(len(posts) for posts in file_plans_dict.values())
        thread_count = sum(1 for posts in file_plans_dict.values() if len(posts) > 1)
        single_count = total_files - thread_count

        self.logger.info(f"📄 總檔案數: {total_files}")
        self.logger.info(f"🐦 總推文數: {total_posts}")
        self.logger.info(f"📝 單則推文: {single_count} 個檔案")
        self.logger.info(f"🧵 Thread: {thread_count} 個檔案")

        # 檔案詳細資訊
        self.logger.info("\\n📋 檔案執行順序:")
        sorted_files = self.sort_files_by_priority(file_plans_dict)

        for i, (file_name, posts_list) in enumerate(sorted_files, 1):
            first_post_time = posts_list[0].get('time', '').strip()
            post_type = "Thread" if len(posts_list) > 1 else "單則"

            if first_post_time:
                target_time = self.parse_time_string(first_post_time)
                if target_time:
                    time_status = self.check_time_validity(target_time)
                    if time_status['is_expired']:
                        time_info = f"⚠️  已過期 ({first_post_time})"
                    else:
                        wait_time = time_status['time_diff']
                        minutes = int(wait_time.total_seconds() // 60)
                        time_info = f"⏰ 等待 {minutes} 分鐘 ({first_post_time})"
                else:
                    time_info = "❌ 時間格式錯誤，立即執行"
            else:
                time_info = "🚀 立即執行"

            self.logger.info(f"  {i}. {file_name} - {post_type} ({len(posts_list)} 則) - {time_info}")

        self.logger.info("="*50)

    def wait_for_scheduled_time(self, target_time: datetime):
        """
        等待到指定時間，顯示倒數計時進度

        Args:
            target_time: 目標時間
        """
        while True:
            current_time = datetime.now(self.timezone)
            time_diff = target_time - current_time

            if time_diff.total_seconds() <= 0:
                break

            # 計算剩餘時間
            total_seconds = int(time_diff.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            seconds = total_seconds % 60

            if hours > 0:
                time_str = f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            else:
                time_str = f"{minutes:02d}:{seconds:02d}"

            self.logger.info(f"⏰ 等待中... 剩餘時間: {time_str}")

            # 等待間隔（較短間隔以提供更好的用戶體驗）
            if total_seconds > 300:  # 超過5分鐘，每分鐘更新
                time.sleep(60)
            elif total_seconds > 60:  # 1-5分鐘，每10秒更新
                time.sleep(10)
            else:  # 最後1分鐘，每秒更新
                time.sleep(1)

        self.logger.info("⏰ 到達指定時間，開始發文!")

    def wait_for_interval(self, seconds: int):
        """
        Thread 內推文間隔等待

        Args:
            seconds: 等待秒數
        """
        if seconds > 0:
            self.logger.info(f"⏳ 等待 {seconds} 秒...")
            time.sleep(seconds)

    def retry_failed_post(self, post_data: Dict[str, str], max_retries: int = 3) -> bool:
        """
        失敗重試機制

        Args:
            post_data: 推文資料
            max_retries: 最大重試次數

        Returns:
            bool: 重試是否成功
        """
        api_config = self.config.get_api_config()
        retry_delay = api_config.get('retry_delay', 60)

        for attempt in range(max_retries):
            self.logger.info(f"🔄 重試發文 (第 {attempt + 1}/{max_retries} 次)...")

            try:
                time.sleep(retry_delay)  # 等待重試間隔

                result = self.twitter_client.post_single_tweet(
                    content=post_data['content'],
                    image_path=post_data.get('image')
                )

                if result and result.get('id'):
                    self.logger.info(f"✅ 重試成功: ID {result['id']}")
                    self.execution_stats['successful_posts'] += 1
                    self.execution_stats['failed_posts'] -= 1  # 修正統計
                    return True

            except Exception as e:
                self.logger.error(f"❌ 重試失敗 (第 {attempt + 1} 次): {e}")

        self.logger.error(f"❌ 重試次數已用盡，推文發布徹底失敗")
        return False

    def _log_execution_summary(self):
        """記錄執行摘要"""
        duration = self.execution_stats['end_time'] - self.execution_stats['start_time']
        duration_minutes = int(duration.total_seconds() // 60)

        self.logger.info("\\n" + "="*50)
        self.logger.info("📊 執行結果摘要")
        self.logger.info("="*50)
        self.logger.info(f"📄 處理檔案: {self.execution_stats['total_files']} 個")
        self.logger.info(f"✅ 成功推文: {self.execution_stats['successful_posts']} 則")
        self.logger.info(f"❌ 失敗推文: {self.execution_stats['failed_posts']} 則")
        self.logger.info(f"⏱️  執行時間: {duration_minutes} 分鐘")

        # API 用量統計
        if hasattr(self.twitter_client, 'get_session_usage'):
            usage_stats = self.twitter_client.get_session_usage()
            self.logger.info(f"📈 API 用量: {usage_stats.get('calls', 'N/A')} 次呼叫")

        self.logger.info("="*50)

    def __str__(self) -> str:
        """字串表示"""
        return f"PostExecutor(interval={self.post_interval}s, timezone={self.timezone})"


if __name__ == "__main__":
    # 測試排程執行器（需要配合 Twitter 客戶端）
    try:
        from .config import load_config

        config = load_config()

        # Mock Twitter 客戶端用於測試
        class MockTwitterClient:
            def __init__(self):
                self.session_api_calls = 0

            def post_single_tweet(self, content, image_path=None):
                self.session_api_calls += 1
                return {'id': f'mock_tweet_{self.session_api_calls}'}

            def post_thread(self, tweets, image_paths=None):
                results = []
                for i, tweet in enumerate(tweets):
                    self.session_api_calls += 1
                    results.append({'id': f'mock_thread_{self.session_api_calls}'})
                return results

            def get_session_usage(self):
                return {'calls': self.session_api_calls}

        mock_client = MockTwitterClient()
        executor = PostExecutor(mock_client, config)

        print("✅ 排程執行器初始化成功")
        print(f"設定: {executor}")

        # 測試檔案排序
        test_files = {
            'immediate.csv': [{'content': '立即發文', 'image': '', 'time': ''}],
            'scheduled.csv': [{'content': '排程發文', 'image': '', 'time': '2024-01-01T10:00:00'}]
        }

        sorted_files = executor.sort_files_by_priority(test_files)
        print(f"✅ 檔案排序測試完成: {len(sorted_files)} 個檔案")

    except Exception as e:
        print(f"❌ 測試失敗: {e}")