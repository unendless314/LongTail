#!/usr/bin/env python3
"""
Phase 15 AI Content Extraction System
主程式入口點 - CLI 介面

使用 ChatGPT API + Web Search Tool，實現高品質內容抓取與清洗
"""

import argparse
import asyncio
import sys
import time
from pathlib import Path
from typing import Optional

# 添加 src 目錄到 Python 路徑
sys.path.insert(0, str(Path(__file__).parent / 'src'))

try:
    from config_manager import ConfigManager
    from logging_utils import setup_phase14_logging, get_logger
    from url_loader import URLLoader
    from chatgpt_client import ChatGPTClient
    from content_processor import ContentProcessor
    from error_logger import ErrorLogger
except ImportError as e:
    print(f"❌ 模組匯入失敗: {e}")
    print("請確認所有依賴模組已正確安裝")
    sys.exit(1)


def parse_arguments():
    """
    解析命令列參數

    Returns:
        argparse.Namespace: 解析後的參數
    """
    parser = argparse.ArgumentParser(
        description="Phase 15 AI Content Extraction System",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用範例:
  python3 main.py                              # 使用預設配置
  python3 main.py --limit 10                   # 限制處理 10 個 URL
  python3 main.py --config config/custom.yaml  # 使用自訂配置
  python3 main.py --result relevant,uncertain  # 只處理相關和不確定的 URL
  python3 main.py --log-level DEBUG            # 啟用詳細日誌
  python3 main.py --url "https://example.com"  # 測試單一 URL
  python3 main.py --sample 5                   # 隨機取樣 5 個記錄 (使用 YAML 設定)
  python3 main.py --id 8508                    # 查詢指定 ID 記錄
        """
    )

    # 配置選項
    parser.add_argument(
        '--config', '-c',
        type=str,
        default='config/settings.yaml',
        help='配置檔案路徑 (預設: config/settings.yaml)'
    )

    # 查詢過濾選項
    parser.add_argument(
        '--limit', '-l',
        type=int,
        default=None,
        help='限制處理的 URL 數量'
    )

    parser.add_argument(
        '--result', '-r',
        type=str,
        default=None,
        help='篩選 result 類型 (例: relevant,uncertain)'
    )

    parser.add_argument(
        '--confidence', '-f',
        type=str,
        default=None,
        help='篩選 confidence 類型 (例: high,medium)'
    )

    # 測試選項
    parser.add_argument(
        '--url', '-u',
        type=str,
        default=None,
        help='測試單一 URL (不從資料庫載入)'
    )

    parser.add_argument(
        '--sample', '-s',
        type=int,
        default=None,
        help='隨機取樣模式，指定取樣數量 (使用 YAML 的 result/confidence 設定)'
    )

    parser.add_argument(
        '--id',
        type=int,
        default=None,
        help='查詢指定 ID 的單一記錄 (忽略所有過濾設定)'
    )

    # 日誌選項
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='控制台日誌等級 (預設: INFO)'
    )

    parser.add_argument(
        '--enable-file-logging',
        action='store_true',
        help='啟用檔案日誌輸出'
    )

    # 輸出選項
    parser.add_argument(
        '--output-dir', '-o',
        type=str,
        default=None,
        help='輸出目錄 (覆蓋配置檔案設定)'
    )

    parser.add_argument(
        '--skip-existing',
        action='store_true',
        default=True,
        help='跳過已存在的檔案 (預設啟用)'
    )

    parser.add_argument(
        '--no-skip-existing',
        action='store_false',
        dest='skip_existing',
        help='重新處理已存在的檔案'
    )

    # 其他選項
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='預覽模式，不實際處理 URL'
    )

    parser.add_argument(
        '--stats-only',
        action='store_true',
        help='只顯示統計資料，不處理 URL'
    )

    return parser.parse_args()


def print_banner():
    """列印系統橫幅"""
    banner = """
╔═══════════════════════════════════════╗
║     Phase 15 AI Content Extraction    ║
║        ChatGPT API + Web Search       ║
╚═══════════════════════════════════════╝
    """
    print(banner)


def validate_environment(config_manager: ConfigManager) -> bool:
    """
    驗證運行環境

    Args:
        config_manager: 配置管理器

    Returns:
        bool: 環境是否有效
    """
    try:
        # 檢查 API Key
        chatgpt_config = config_manager.get_chatgpt_config()
        if not chatgpt_config.get('api_key'):
            print("❌ 錯誤: 未設定 OPENAI_API_KEY 環境變數")
            print("請在 .env 檔案中設定您的 OpenAI API Key")
            return False

        # 檢查資料庫路徑
        db_path = config_manager.config['database']['path']
        if not Path(db_path).exists():
            print(f"❌ 錯誤: 找不到 Phase 8 資料庫: {db_path}")
            print("請確認 Phase 8 智能篩選系統已正確運行並產生資料庫")
            return False

        # 檢查輸出目錄權限
        output_dir = Path(config_manager.config['output']['markdown_dir'])
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except PermissionError:
            print(f"❌ 錯誤: 無法創建輸出目錄: {output_dir}")
            print("請檢查目錄權限")
            return False

        return True

    except Exception as e:
        print(f"❌ 環境驗證失敗: {e}")
        return False


def override_config_from_args(config_manager: ConfigManager, args: argparse.Namespace):
    """
    使用命令列參數覆蓋配置

    Args:
        config_manager: 配置管理器
        args: 命令列參數
    """
    # 查詢過濾參數
    if args.result:
        result_list = [r.strip() for r in args.result.split(',')]
        config_manager.config['query']['result'] = result_list

    if args.confidence:
        confidence_list = [c.strip() for c in args.confidence.split(',')]
        config_manager.config['query']['confidence'] = confidence_list

    if args.limit:
        config_manager.config['query']['limit'] = args.limit

    # 輸出參數
    if args.output_dir:
        config_manager.config['output']['markdown_dir'] = args.output_dir

    config_manager.config['output']['skip_existing'] = args.skip_existing


async def test_single_url(url: str, config_manager: ConfigManager):
    """
    測試單一 URL 處理

    Args:
        url: 待測試的 URL
        config_manager: 配置管理器
    """
    logger = get_logger(__name__)

    try:
        print(f"\n🧪 測試 URL: {url}")

        # 創建虛擬 URLRecord
        from url_loader import URLRecord
        test_record = URLRecord(
            id=999999,
            url=url,
            title="測試 URL",
            published=None,
            result="test",
            confidence="unknown"
        )

        # 初始化 ChatGPT 客戶端
        chatgpt_client = ChatGPTClient(config_manager.get_chatgpt_config())

        # 測試 API 調用
        start_time = time.time()
        result = await chatgpt_client.extract_content(test_record)
        processing_time = time.time() - start_time

        if result.success:
            print(f"✅ 處理成功 ({processing_time:.2f}s)")
            print(f"📄 內容長度: {len(result.content)} 字元")

            # 顯示內容預覽
            lines = result.content.split('\n')
            preview_lines = lines[:10] if len(lines) > 10 else lines
            print("\n📋 內容預覽:")
            for line in preview_lines:
                print(f"   {line}")
            if len(lines) > 10:
                print(f"   ... (還有 {len(lines) - 10} 行)")

        else:
            print(f"❌ 處理失敗: {result.error_message}")

    except Exception as e:
        logger.error(f"單一 URL 測試失敗: {e}", exc_info=True)
        print(f"❌ 測試失敗: {e}")


def progress_callback(current: int, total: int, result):
    """
    進度回調函數

    Args:
        current: 當前處理數量
        total: 總數量
        result: 處理結果
    """
    percentage = (current / total * 100) if total > 0 else 0
    status = "✅" if result.success else "❌"

    # 簡潔的進度顯示，包含 URL ID 和狀態
    print(f"\r[{current:3d}/{total:3d}] ({percentage:5.1f}%) {status} URL {result.url_id}", end='', flush=True)

    # 如果是最後一個，換行
    if current == total:
        print()  # 換行，讓後續輸出不會被覆蓋


async def main():
    """主程式邏輯"""
    try:
        # 解析命令列參數
        args = parse_arguments()

        # 顯示橫幅
        print_banner()

        # 載入配置
        print("🔧 載入配置...")
        try:
            config_manager = ConfigManager(config_path=args.config)
        except Exception as e:
            print(f"❌ 配置載入失敗: {e}")
            return 1

        # 統一初始化日誌系統 (關鍵步驟)
        setup_phase14_logging(
            config_manager=config_manager,
            enable_file_logging=args.enable_file_logging,
            console_level=args.log_level
        )

        # 現在可以安全地使用日誌器
        logger = get_logger(__name__)
        logger.info("Phase 15 AI Content Extraction System started")

        # 覆蓋配置
        override_config_from_args(config_manager, args)

        # 驗證環境
        print("🔍 驗證環境...")
        if not validate_environment(config_manager):
            return 1

        # 初始化組件
        print("⚙️  初始化組件...")
        url_loader = URLLoader(db_path=config_manager.config['database']['path'])
        chatgpt_client = ChatGPTClient(config=config_manager.get_chatgpt_config())
        error_logger = ErrorLogger(logs_dir=config_manager.config['output']['logs_dir'])
        content_processor = ContentProcessor(
            chatgpt_client,
            output_config=config_manager.config['output'],
            processing_config=config_manager.config['processing'],
            error_logger=error_logger
        )

        # 單一 URL 測試模式
        if args.url:
            await test_single_url(args.url, config_manager)
            return 0

        # 使用上下文管理器載入 URL 記錄
        print("📥 載入 URL 記錄...")
        with url_loader:
            # 根據不同模式載入 URL
            if args.id:
                # ID 模式：忽略所有設定，直接查詢指定 ID
                print(f"🎯 ID 查詢模式：查詢 ID {args.id}")
                single_record = url_loader.query_by_id(args.id)
                if not single_record:
                    print(f"❌ 找不到 ID {args.id} 的記錄")
                    return 1

                # 檢查內容類型支援性（即使是 ID 查詢也要基本驗證）
                if not single_record.is_supported_content_type():
                    file_ext = single_record.get_file_extension()
                    print(f"⚠️  ID {args.id} 是不支援的檔案類型: .{file_ext}")
                    print(f"URL: {single_record.url}")
                    print("此檔案類型無法進行內容抓取，已跳過處理")
                    return 1

                urls = [single_record]
                print(f"✅ 找到記錄：{single_record.title[:60]}...")

            elif args.sample:
                # Sample 模式：使用 YAML 設定但改為隨機查詢
                print(f"🎲 隨機取樣模式：取樣 {args.sample} 個記錄")

                # 需要對每個 result 類型分別取樣
                query_config = config_manager.get_query_config()
                result_types = query_config.get('result', ['relevant'])
                if isinstance(result_types, str):
                    result_types = [result_types]

                urls = []
                sample_per_type = max(1, args.sample // len(result_types))  # 平均分配

                for result_type in result_types:
                    sampled = url_loader.query_sample(result=result_type, limit=sample_per_type)
                    urls.extend(sampled)
                    print(f"   {result_type}: {len(sampled)} 個記錄")

                # 如果總數不夠，補充第一個類型的記錄
                if len(urls) < args.sample and result_types:
                    remaining = args.sample - len(urls)
                    extra = url_loader.query_sample(result=result_types[0], limit=remaining)
                    urls.extend(extra)

                # 限制到指定數量並隨機打亂
                import random
                urls = urls[:args.sample]
                random.shuffle(urls)

                print(f"📊 隨機取樣完成：{len(urls)} 個 URL 記錄")

            else:
                # 一般模式：按照 YAML 配置查詢
                urls = url_loader.load_urls(query_config=config_manager.get_query_config())
                print(f"📊 載入了 {len(urls)} 個 URL 記錄")

            if not urls:
                print("⚠️  未找到符合條件的 URL 記錄")
                if not (args.id or args.sample):
                    print("請檢查資料庫內容和查詢條件")
                return 1

            # 統計模式
            if args.stats_only:
                stats = url_loader.get_stats()
                print("\n📈 資料庫統計:")
                for key, value in stats.items():
                    print(f"   {key}: {value}")
                return 0

            # 預覽模式
            if args.dry_run:
                print("\n🔍 預覽模式 - 不會實際處理 URL")
                for i, url_record in enumerate(urls[:5], 1):
                    print(f"   {i}. URL {url_record.id}: {url_record.title[:60]}...")
                if len(urls) > 5:
                    print(f"   ... 還有 {len(urls) - 5} 個 URL")
                return 0

        # 開始批量處理
        print(f"\n🚀 開始處理 {len(urls)} 個 URL...")
        print("=" * 50)

        start_time = time.time()
        batch_results = await content_processor.process_batch(
            urls,
            progress_callback=progress_callback
        )

        # 處理完成後的統計報告
        total_time = time.time() - start_time
        print(f"\n\n📋 處理完成報告")
        print("=" * 50)
        print(f"總處理時間: {total_time:.2f} 秒")
        print(f"總 URL 數量: {batch_results['total_urls']}")
        print(f"成功處理: {batch_results['successful']}")
        print(f"處理失敗: {batch_results['failed']}")
        print(f"跳過檔案: {batch_results['skipped']}")
        print(f"成功率: {batch_results['success_rate']:.1f}%")
        print(f"平均處理時間: {batch_results['avg_processing_time']:.2f} 秒/URL")
        print(f"API 調用次數: {batch_results['api_calls']}")

        # 錯誤統計
        error_stats = error_logger.get_session_statistics()
        if error_stats['total_errors'] > 0:
            print(f"\n⚠️  錯誤統計:")
            print(f"總錯誤數: {error_stats['total_errors']}")
            print(f"可重試錯誤: {error_stats['retryable_errors']}")
            print(f"不可重試錯誤: {error_stats['non_retryable_errors']}")

            # 顯示錯誤類型分佈
            if error_stats['error_types']:
                print("錯誤類型分佈:")
                for error_type, count in error_stats['error_types'].items():
                    description = error_logger.get_error_description(error_type)
                    print(f"  - {error_type}: {count} ({description})")
        else:
            print(f"\n✅ 無錯誤發生")

        # 成功率評估
        success_rate = batch_results['success_rate']
        if success_rate >= 80:
            print("\n🎉 處理品質: 優秀")
        elif success_rate >= 60:
            print("\n👍 處理品質: 良好")
        elif success_rate >= 40:
            print("\n⚠️  處理品質: 需改善")
        else:
            print("\n❌ 處理品質: 需要檢查配置和網路狀況")

        logger.info(f"Batch processing completed: {batch_results['successful']}/{batch_results['total_urls']} successful")
        return 0

    except KeyboardInterrupt:
        print("\n\n⏹️  用戶中斷，程式停止")
        return 130

    except Exception as e:
        print(f"\n❌ 程式執行錯誤: {e}")
        if '--log-level' in sys.argv and 'DEBUG' in sys.argv:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        print(f"❌ 程式啟動失敗: {e}")
        sys.exit(1)