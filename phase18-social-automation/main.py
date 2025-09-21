#!/usr/bin/env python3
"""
Phase 18 社群內容自動化生成系統

主程式進入點，提供完整的 CLI 介面用於：
- 批量處理 Markdown 文章
- 多平台內容生成
- 並行 API 調用
- 結構化結果輸出
"""

import argparse
import asyncio
import sys
import logging
from pathlib import Path
from typing import List
import time
from dotenv import load_dotenv

# 載入 .env 檔案
load_dotenv()

# 添加 src 目錄到 Python 路徑（用於開發環境）
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.config_manager import ConfigManager
from src.platform_router import PlatformRouter
from src.output_manager import OutputManager
from src.logging_utils import setup_logging, TokenTracker
from src.data_models import ArticleInput, BatchProcessResult
from src.exceptions import ConfigError, PlatformError, OutputError


def parse_arguments() -> argparse.Namespace:
    """解析命令行參數"""
    parser = argparse.ArgumentParser(
        description="Phase 18 社群內容自動化生成系統",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用範例:
  python main.py                                    # 使用預設配置
  python main.py --config config/dev.yaml          # 使用開發配置
  python main.py --config config/dev.yaml --log-level DEBUG  # 開啟詳細日誌

環境變數:
  GEMINI_API_KEY    Gemini API 金鑰
  OPENAI_API_KEY    OpenAI API 金鑰
        """
    )

    parser.add_argument(
        "--config",
        default="config/settings.yaml",
        help="配置檔案路徑 (預設: config/settings.yaml)"
    )

    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        help="日誌級別 (預設: INFO)"
    )

    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="模擬運行，不實際調用 API 或寫入檔案"
    )

    parser.add_argument(
        "--input-dir",
        help="輸入目錄路徑 (覆蓋配置檔案中的設定)"
    )

    parser.add_argument(
        "--output-dir",
        help="輸出目錄路徑 (覆蓋配置檔案中的設定)"
    )

    return parser.parse_args()


async def main():
    """主程式進入點"""
    # 解析命令行參數
    args = parse_arguments()

    print("🚀 Phase 18 社群內容自動化生成系統")
    print("=" * 60)

    try:
        # 初始化配置管理器
        print(f"📁 載入配置檔案: {args.config}")
        config_manager = ConfigManager(args.config)

        # 覆蓋配置（如果提供了命令行參數）
        if args.input_dir:
            config_manager.config['input']['folder_path'] = args.input_dir
        if args.output_dir:
            config_manager.config['output']['base_path'] = args.output_dir

        # 初始化日誌系統
        setup_logging(config_manager, log_level=args.log_level)
        logger = logging.getLogger(__name__)

        logger.info("Phase 18 system starting up")
        logger.info(f"Configuration: {config_manager.config_path}")

        # 顯示系統配置摘要
        print(f"📋 {config_manager.get_config_summary()}")

        # 驗證配置
        if not validate_configuration(config_manager):
            return 1

        if args.dry_run:
            print("🔍 模擬運行模式 - 不會實際調用 API 或寫入檔案")
            logger.info("Dry run mode enabled")
            return await dry_run_simulation(config_manager)

        # 初始化核心組件
        print("\n🔧 初始化系統組件...")
        router = PlatformRouter(config_manager)
        output_manager = OutputManager(config_manager)
        token_tracker = TokenTracker()

        print(f"✅ {router.get_system_summary()}")

        # 取得輸入檔案
        input_folder = config_manager.get_input_config()['folder_path']
        input_files = get_input_files(input_folder)

        if not input_files:
            print(f"⚠️  在 {input_folder} 中未找到 .md 檔案")
            return 1

        print(f"\n📄 找到 {len(input_files)} 個檔案待處理")

        # 批量處理
        start_time = time.time()
        successful_files = 0
        total_results = 0
        all_results = {}

        for i, file_path in enumerate(input_files, 1):
            try:
                print(f"\n[{i}/{len(input_files)}] 處理: {Path(file_path).name}")

                # 載入文章
                article = load_article(file_path)
                logger.info(f"Processing article {article.id} from {file_path}")

                # 處理文章
                results = await router.process_article(article.content, article.id)

                if results:
                    # 保存結果
                    saved_paths = []
                    for result in results:
                        file_path = output_manager.save_result(result)
                        saved_paths.append(file_path)

                        # 更新 token 統計
                        token_tracker.log_api_call(
                            result.provider,
                            result.token_usage.input_tokens,
                            result.token_usage.output_tokens
                        )

                    all_results[article.id] = results
                    total_results += len(results)
                    successful_files += 1

                    print(f"  ✅ 成功生成 {len(results)} 個結果")
                    for path in saved_paths:
                        print(f"    📝 {path}")
                else:
                    print(f"  ❌ 處理失敗：無結果生成")

            except Exception as e:
                print(f"  ❌ 處理失敗: {e}")
                logger.error(f"Failed to process {file_path}: {e}")
                all_results[article.id if 'article' in locals() else Path(file_path).stem] = []

        # 處理完成統計
        processing_time = time.time() - start_time

        print(f"\n📊 處理完成摘要")
        print("=" * 40)
        print(f"✅ 成功處理檔案: {successful_files}/{len(input_files)}")
        print(f"✅ 總生成結果: {total_results}")
        print(f"✅ 處理時間: {processing_time:.2f} 秒")
        print(f"✅ {token_tracker.get_summary()}")

        # 生成摘要報告
        if all_results:
            try:
                report_path = output_manager.create_summary_report(all_results)
                print(f"📈 摘要報告: {report_path}")
            except Exception as e:
                logger.warning(f"Failed to create summary report: {e}")

        # 顯示輸出目錄資訊
        output_summary = output_manager.get_output_summary()
        print(f"\n📁 輸出目錄: {output_summary['base_path']}")
        for directory, count in output_summary['directory_stats'].items():
            print(f"  {directory}: {count} 個檔案")

        logger.info("Phase 18 processing completed successfully")
        return 0 if successful_files > 0 else 1

    except KeyboardInterrupt:
        print("\n⚠️  用戶中斷操作")
        logger.info("Processing interrupted by user")
        return 130

    except ConfigError as e:
        print(f"❌ 配置錯誤: {e}")
        logger.error(f"Configuration error: {e}")
        return 2

    except Exception as e:
        print(f"❌ 系統錯誤: {e}")
        logger.error(f"System error: {e}", exc_info=True)
        return 1


async def dry_run_simulation(config_manager: ConfigManager) -> int:
    """模擬運行模式"""
    print("\n🔍 模擬運行 - 系統檢查")

    try:
        # 檢查平台配置
        platform_config = config_manager.get_platform_config()
        enabled_platforms = config_manager.get_enabled_platforms()
        print(f"✅ 平台配置: {len(enabled_platforms)} 個啟用平台")

        # 檢查 API 配置
        enabled_apis = config_manager.get_enabled_apis()
        print(f"✅ API 配置: {len(enabled_apis)} 個啟用 API")

        # 檢查輸入目錄
        input_folder = config_manager.get_input_config()['folder_path']
        input_files = get_input_files(input_folder)
        print(f"✅ 輸入檔案: {len(input_files)} 個 .md 檔案")

        # 檢查輸出目錄
        output_dir = Path(config_manager.get_output_config()['base_path'])
        print(f"✅ 輸出目錄: {output_dir} ({'存在' if output_dir.exists() else '將創建'})")

        # 模擬處理統計
        estimated_api_calls = len(input_files) * len(enabled_platforms) * len(enabled_apis)
        print(f"\n📊 預估統計")
        print(f"  - 預估 API 調用次數: {estimated_api_calls}")
        print(f"  - 預估輸出檔案數: {len(input_files) * len(enabled_platforms) * len(enabled_apis)}")

        print("\n✅ 模擬運行完成 - 系統配置正常")
        return 0

    except Exception as e:
        print(f"❌ 模擬運行發現問題: {e}")
        return 1


def validate_configuration(config_manager: ConfigManager) -> bool:
    """驗證配置完整性"""
    try:
        # 檢查 API Key
        enabled_apis = config_manager.get_enabled_apis()
        for api_name in enabled_apis:
            try:
                api_key = config_manager.get_api_key(api_name)
                print(f"✅ {api_name.upper()} API Key: 已設定")
            except ConfigError:
                print(f"⚠️  {api_name.upper()} API Key: 未設定（請設定環境變數）")
                return False

        # 檢查輸入目錄
        input_path = Path(config_manager.get_input_config()['folder_path'])
        if not input_path.exists():
            print(f"⚠️  輸入目錄不存在: {input_path}")
            return False

        return True

    except Exception as e:
        print(f"❌ 配置驗證失敗: {e}")
        return False


def get_input_files(input_folder: str) -> List[str]:
    """獲取要處理的檔案清單"""
    import glob

    path = Path(input_folder)

    if not path.is_dir():
        raise ValueError(f"Input folder does not exist: {input_folder}")

    # 找所有 .md 檔案
    md_files = glob.glob(str(path / "*.md"))
    return sorted(md_files)  # 排序確保處理順序一致


def load_article(file_path: str) -> ArticleInput:
    """載入文章並解析 ID"""
    path = Path(file_path)

    # 從檔名解析 ID（假設格式：2370_title.md）
    filename = path.stem
    article_id = filename.split('_')[0] if '_' in filename else filename

    # 限制 ID 長度為 200 字元，避免檔名過長問題
    if len(article_id) > 200:
        article_id = article_id[:200]
        logging.warning(f"Article ID truncated to 200 chars: {article_id}")

    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    return ArticleInput(
        id=article_id,
        title=filename,
        content=content,
        file_path=str(path)
    )


if __name__ == "__main__":
    # 設定基本日誌（在正式日誌系統初始化之前）
    logging.basicConfig(
        level=logging.WARNING,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # 運行主程式
    exit_code = asyncio.run(main())
    sys.exit(exit_code)