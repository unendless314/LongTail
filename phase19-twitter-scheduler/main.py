#!/usr/bin/env python3
"""
Twitter 自動排程發文系統 - 主程式

執行模式：按需執行
運行方式：python3 main.py
功能：掃描檔案 → 解析內容 → 排程發文 → 統計回報

架構：
- config.py: 配置管理
- file_parser.py: 檔案解析
- scheduler.py: 排程執行
- twitter_client.py: API 客戶端
"""

import os
import sys
import logging
import shutil
from datetime import datetime
from typing import Dict, List, Any

# 添加 src 目錄到 Python 路徑
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.config import Config, ConfigError, load_config
from src.file_parser import FileParser, FileParseError
from src.scheduler import PostExecutor, SchedulerError
from src.twitter_client import TwitterClient, TwitterAPIError


class TwitterSchedulerApp:
    """Twitter 自動排程發文應用程式"""

    def __init__(self):
        """初始化應用程式"""
        self.config = None
        self.logger = None
        self.file_parser = None
        self.twitter_client = None
        self.post_executor = None

        # 統計資料
        self.app_stats = {
            'start_time': datetime.now(),
            'end_time': None,
            'files_processed': 0,
            'files_failed': 0,
            'total_posts': 0,
            'successful_posts': 0,
            'failed_posts': 0
        }

    def setup_logging(self):
        """設置日誌系統"""
        try:
            # 取得日誌配置
            log_config = self.config.get_logging_config()
            log_level = getattr(logging, log_config.get('level', 'INFO').upper())

            # 確保 logs 目錄存在
            logs_path = self.config.get_paths().get('logs', 'logs')
            os.makedirs(logs_path, exist_ok=True)

            # 設置日誌格式
            formatter = logging.Formatter(
                '[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )

            # 控制台處理器
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(log_level)
            console_handler.setFormatter(formatter)

            # 檔案處理器
            today = datetime.now().strftime('%Y-%m-%d')
            log_file = os.path.join(logs_path, f'{today}.log')
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(log_level)
            file_handler.setFormatter(formatter)

            # 設置根日誌器
            root_logger = logging.getLogger()
            root_logger.setLevel(log_level)
            root_logger.addHandler(console_handler)
            root_logger.addHandler(file_handler)

            # 取得應用程式日誌器
            self.logger = logging.getLogger('main')

            # 自動清理舊日誌
            if log_config.get('auto_cleanup', True):
                self.cleanup_old_logs()

            self.logger.info("✅ 日誌系統初始化完成")

        except Exception as e:
            print(f"❌ 日誌系統初始化失敗: {e}")
            raise

    def cleanup_old_logs(self):
        """清理舊日誌檔案"""
        try:
            log_config = self.config.get_logging_config()
            retention_days = log_config.get('retention_days', 7)
            logs_path = self.config.get_paths().get('logs', 'logs')

            if not os.path.exists(logs_path):
                return

            current_time = datetime.now()
            cleaned_count = 0

            for file_name in os.listdir(logs_path):
                if not file_name.endswith('.log'):
                    continue

                file_path = os.path.join(logs_path, file_name)
                try:
                    # 檢查檔案修改時間
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    days_old = (current_time - file_mtime).days

                    if days_old > retention_days:
                        os.remove(file_path)
                        cleaned_count += 1

                except Exception as e:
                    self.logger.warning(f"清理日誌檔案失敗: {file_path} - {e}")

            if cleaned_count > 0:
                self.logger.info(f"🧹 清理了 {cleaned_count} 個舊日誌檔案")

        except Exception as e:
            if self.logger:
                self.logger.warning(f"日誌清理失敗: {e}")

    def initialize_modules(self):
        """初始化所有模組"""
        try:
            self.logger.info("🔧 初始化系統模組...")

            # 初始化檔案解析器
            self.file_parser = FileParser(self.config)
            self.logger.info("✅ 檔案解析器初始化完成")

            # 初始化 Twitter 客戶端
            self.twitter_client = TwitterClient(self.config)
            self.logger.info("✅ Twitter API 客戶端初始化完成")

            # 初始化排程執行器
            self.post_executor = PostExecutor(self.twitter_client, self.config)
            self.logger.info("✅ 排程執行器初始化完成")

            self.logger.info("🚀 所有模組初始化完成")

        except TwitterAPIError as e:
            self.logger.error(f"❌ Twitter API 初始化失敗: {e}")
            raise
        except Exception as e:
            self.logger.error(f"❌ 模組初始化失敗: {e}")
            raise

    def scan_and_parse_files(self) -> Dict[str, List[Dict[str, str]]]:
        """掃描並解析所有檔案"""
        try:
            self.logger.info("📂 開始掃描和解析檔案...")

            file_plans = self.file_parser.scan_and_parse_all()

            if not file_plans:
                self.logger.warning("⚠️  沒有找到可處理的檔案")
                return {}

            self.app_stats['files_processed'] = len(file_plans)
            self.app_stats['total_posts'] = sum(len(posts) for posts in file_plans.values())

            self.logger.info(f"📋 檔案掃描完成: {len(file_plans)} 個檔案，{self.app_stats['total_posts']} 則推文")

            return file_plans

        except FileParseError as e:
            self.logger.error(f"❌ 檔案解析失敗: {e}")
            raise
        except Exception as e:
            self.logger.error(f"❌ 檔案掃描失敗: {e}")
            raise

    def execute_posting_plan(self, file_plans: Dict[str, List[Dict[str, str]]]) -> Dict[str, Any]:
        """執行發文計劃"""
        try:
            self.logger.info("🐦 開始執行發文計劃...")

            # 執行發文
            execution_results = self.post_executor.execute_file_plans(file_plans)

            # 更新統計
            self.app_stats['successful_posts'] = execution_results.get('successful_posts', 0)
            self.app_stats['failed_posts'] = execution_results.get('failed_posts', 0)

            return execution_results

        except SchedulerError as e:
            self.logger.error(f"❌ 排程執行失敗: {e}")
            raise
        except TwitterAPIError as e:
            self.logger.error(f"❌ Twitter API 執行失敗: {e}")
            raise
        except Exception as e:
            self.logger.error(f"❌ 發文計劃執行失敗: {e}")
            raise

    def process_completed_files(self, execution_results: Dict[str, Any]):
        """處理已完成的檔案"""
        try:
            file_config = self.config.get_file_processing_config()
            delete_after_post = file_config.get('delete_after_post', False)
            backup_processed = file_config.get('backup_processed', True)
            backup_folder = file_config.get('backup_folder', 'processed')

            if not delete_after_post and not backup_processed:
                self.logger.info("📄 檔案處理設定：保留原檔案不做處理")
                return

            self.logger.info("📄 開始處理已完成的檔案...")

            # 確保備份目錄存在
            if backup_processed:
                os.makedirs(backup_folder, exist_ok=True)

            processed_count = 0
            failed_count = 0

            # 只處理成功發文的檔案
            successful_files = execution_results.get('successful_files', [])
            failed_files = execution_results.get('failed_files', [])

            if failed_files:
                self.logger.info(f"⚠️  跳過失敗檔案: {', '.join(failed_files)}")

            for file_name in successful_files:
                try:
                    # 找到檔案的完整路徑
                    full_path = self.file_parser.get_file_full_path(file_name)
                    if not full_path or not os.path.exists(full_path):
                        self.logger.warning(f"找不到檔案: {file_name}")
                        failed_count += 1
                        continue

                    if backup_processed and not delete_after_post:
                        # 僅備份，不刪除原檔案
                        backup_path = os.path.join(backup_folder, file_name)
                        shutil.copy2(full_path, backup_path)
                        self.logger.info(f"📦 檔案已備份: {file_name}")

                    elif backup_processed and delete_after_post:
                        # 備份後刪除原檔案
                        backup_path = os.path.join(backup_folder, file_name)
                        shutil.move(full_path, backup_path)
                        self.logger.info(f"📦 檔案已移動至備份: {file_name}")

                    elif delete_after_post:
                        # 直接刪除，不備份
                        os.remove(full_path)
                        self.logger.info(f"🗑️  檔案已刪除: {file_name}")

                    processed_count += 1

                except Exception as e:
                    self.logger.error(f"❌ 處理檔案失敗: {file_name} - {e}")
                    failed_count += 1

            self.logger.info(f"📄 檔案處理完成: {processed_count} 成功，{failed_count} 失敗")

        except Exception as e:
            self.logger.error(f"❌ 檔案處理流程失敗: {e}")

    def display_final_summary(self, execution_results: Dict[str, Any]):
        """顯示最終執行摘要"""
        try:
            self.app_stats['end_time'] = datetime.now()
            duration = self.app_stats['end_time'] - self.app_stats['start_time']
            duration_minutes = int(duration.total_seconds() // 60)

            self.logger.info("\\n" + "="*60)
            self.logger.info("🎉 Twitter 自動排程發文系統 - 執行完成")
            self.logger.info("="*60)

            # 檔案統計
            self.logger.info(f"📄 處理檔案: {self.app_stats['files_processed']} 個")
            self.logger.info(f"📝 總推文數: {self.app_stats['total_posts']} 則")

            # 發文結果
            success_rate = (
                self.app_stats['successful_posts'] / self.app_stats['total_posts'] * 100
                if self.app_stats['total_posts'] > 0 else 0
            )
            self.logger.info(f"✅ 成功推文: {self.app_stats['successful_posts']} 則")
            self.logger.info(f"❌ 失敗推文: {self.app_stats['failed_posts']} 則")
            self.logger.info(f"📊 成功率: {success_rate:.1f}%")

            # 時間統計
            self.logger.info(f"⏱️  執行時間: {duration_minutes} 分鐘")

            # API 用量統計
            if self.twitter_client:
                usage_stats = self.twitter_client.get_session_usage()
                self.logger.info(f"📈 API 呼叫: {usage_stats.get('calls', 'N/A')} 次")
                self.logger.info(f"🎯 API 成功率: {usage_stats.get('success_rate', 0):.1f}%")
                self.logger.info(f"🆓 Free Tier 剩餘: {usage_stats.get('free_tier_remaining', 'N/A')} 次")

            self.logger.info("="*60)

            # 根據結果顯示不同訊息
            if self.app_stats['successful_posts'] == self.app_stats['total_posts']:
                self.logger.info("🎉 所有推文發布成功！")
            elif self.app_stats['successful_posts'] > 0:
                self.logger.info("⚠️  部分推文發布成功，請檢查失敗項目")
            else:
                self.logger.error("❌ 所有推文發布失敗，請檢查配置和憑證")

        except Exception as e:
            self.logger.error(f"❌ 顯示最終摘要失敗: {e}")

    def run(self) -> int:
        """
        運行主程式

        Returns:
            int: 退出代碼 (0=成功, 1=失敗)
        """
        try:
            # 1. 載入配置
            self.logger.info("🚀 Twitter 自動排程發文系統啟動")
            self.logger.info("⚙️  載入配置...")
            self.config = load_config()
            self.config.validate_credentials()
            self.logger.info("✅ 配置載入完成")

            # 2. 初始化模組
            self.initialize_modules()

            # 3. 掃描和解析檔案
            file_plans = self.scan_and_parse_files()
            if not file_plans:
                self.logger.warning("🔚 沒有檔案需要處理，程式結束")
                return 0

            # 4. 執行發文計劃
            execution_results = self.execute_posting_plan(file_plans)

            # 5. 處理已完成的檔案
            self.process_completed_files(execution_results)

            # 6. 顯示最終摘要
            self.display_final_summary(execution_results)

            # 7. 判斷退出代碼
            if self.app_stats['failed_posts'] == 0:
                self.logger.info("🎉 程式執行成功完成")
                return 0
            else:
                self.logger.warning("⚠️  程式執行完成但有失敗項目")
                return 1

        except ConfigError as e:
            if self.logger:
                self.logger.error(f"❌ 配置錯誤: {e}")
            else:
                print(f"❌ 配置錯誤: {e}")
            return 1

        except TwitterAPIError as e:
            if self.logger:
                self.logger.error(f"❌ Twitter API 錯誤: {e}")
            else:
                print(f"❌ Twitter API 錯誤: {e}")
            return 1

        except KeyboardInterrupt:
            if self.logger:
                self.logger.info("⚠️  使用者中斷程式執行")
            else:
                print("⚠️  使用者中斷程式執行")
            return 1

        except Exception as e:
            if self.logger:
                self.logger.error(f"❌ 程式執行失敗: {e}")
            else:
                print(f"❌ 程式執行失敗: {e}")
            return 1


def main():
    """主函數入口"""
    # 檢查 Python 版本
    if sys.version_info < (3, 8):
        print("❌ 需要 Python 3.8 或更高版本")
        return 1

    # 檢查當前目錄
    if not os.path.exists('config.yaml'):
        print("❌ 找不到 config.yaml 檔案，請確認在正確的專案目錄下執行")
        return 1

    # 創建並運行應用程式
    app = TwitterSchedulerApp()

    try:
        # 先載入基本配置以設置日誌
        app.config = load_config()
        app.setup_logging()

        # 運行主程式
        return app.run()

    except Exception as e:
        print(f"❌ 程式啟動失敗: {e}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)