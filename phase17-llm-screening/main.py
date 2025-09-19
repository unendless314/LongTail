#!/usr/bin/env python3
"""
Phase 17 LLM篩選模塊 - 主程序入口
純處理層設計：Phase 16 SQLite → LLM篩選 → 結果標記
"""

import sys
import argparse
import logging
from pathlib import Path

# 添加 src 目錄到 Python path
sys.path.append(str(Path(__file__).parent / "src"))

from src.config_manager import ConfigManager
from src.models import ConfigData
from src.database_adapter import DatabaseAdapter
from src.chatgpt_screener import ChatGPTScreener
from src.batch_processor import BatchProcessor


def setup_logging(config: ConfigData) -> logging.Logger:
    """設置基本日誌系統 (MVP: 標準 logging，無輪轉)"""
    log_dir = Path(config.log_dir)
    log_dir.mkdir(parents=True, exist_ok=True)  # 支援巢狀目錄建立

    # 基本日誌配置
    log_format = '%(asctime)s - %(levelname)s - %(name)s - %(message)s'

    # 配置根 logger
    logging.basicConfig(
        level=getattr(logging, config.log_level.upper()),
        format=log_format,
        handlers=[
            # 主日誌文件
            logging.FileHandler(log_dir / "phase17.log", encoding='utf-8'),
            # 控制台輸出
            logging.StreamHandler(sys.stdout)
        ]
    )

    # 錯誤專用 logger
    error_logger = logging.getLogger('errors')
    error_handler = logging.FileHandler(log_dir / "errors.log", encoding='utf-8')
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(logging.Formatter(log_format))
    error_logger.addHandler(error_handler)

    return logging.getLogger('phase17')


def parse_arguments() -> argparse.Namespace:
    """解析命令行參數"""
    parser = argparse.ArgumentParser(
        description='Phase 17 LLM篩選模塊 - 從 Phase 16 數據中篩選相關項目',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用範例:
  python main.py                    # 完整處理
  python main.py --limit 100        # 限制處理 100 篇
  python main.py --dry-run           # 預覽模式，不寫入數據庫
  python main.py --stats-only        # 僅顯示統計，不處理
        """
    )

    parser.add_argument(
        '--limit',
        type=int,
        help='限制處理的文章數量 (用於測試)'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='乾燥運行模式，預覽處理但不寫入數據庫'
    )

    parser.add_argument(
        '--stats-only',
        action='store_true',
        help='僅顯示統計數據，不執行處理'
    )

    return parser.parse_args()


def show_stats_only(config: ConfigData, logger: logging.Logger):
    """僅顯示統計模式"""
    logger.info("=== Phase 17 篩選統計 ===")
    logger.info("數據庫路徑: %s", config.db_path)
    logger.info("批次大小: %d", config.batch_size)
    logger.info("LLM 模型: %s", config.chatgpt_model)
    logger.info("註: 統計模式無需 OpenAI API key")

    try:
        # 初始化數據庫適配器
        db_config = {
            'db_path': config.db_path,
            'timeout': config.db_timeout,
            'max_retries': config.db_max_retries
        }
        db_adapter = DatabaseAdapter(**db_config)

        # 獲取真實統計數據
        stats = db_adapter.get_screening_stats()
        breakdown = db_adapter.get_screening_breakdown()

        logger.info("總 URL 數量: %d", stats['total_urls'])
        logger.info("有摘要的 URL: %d", stats['urls_with_summary'])
        logger.info("待篩選 URL 數量: %d", stats['unscreened_count'])
        logger.info("已篩選數量: %d", stats['screened_count'])

        if stats['screened_count'] > 0:
            logger.info("篩選結果分類:")
            logger.info("  - 相關 (relevant): %d", breakdown['relevant'])
            logger.info("  - 不相關 (irrelevant): %d", breakdown['irrelevant'])
            logger.info("  - 不確定 (uncertain): %d", breakdown['uncertain'])
        else:
            logger.info("尚無篩選結果")

    except Exception as e:
        logger.error("獲取統計數據失敗: %s", e)
        logger.info("請檢查 Phase 16 數據庫是否存在且可訪問")


def main_processing(config: ConfigData, args: argparse.Namespace, logger: logging.Logger):
    """主處理邏輯 (里程碑三: 使用 BatchProcessor)"""
    logger.info("開始 LLM 篩選處理")
    logger.info("配置: 批次大小=%d, 限制數量=%s, 乾燥運行=%s",
               config.batch_size, args.limit or "無限制", args.dry_run)

    try:
        # 1. 初始化 DatabaseAdapter
        logger.info("初始化數據庫連接...")
        db_config = {
            'db_path': config.db_path,
            'timeout': config.db_timeout,
            'max_retries': config.db_max_retries
        }
        db_adapter = DatabaseAdapter(**db_config)

        # 2. 初始化 ChatGPTScreener
        logger.info("初始化 ChatGPT 篩選器...")
        import os
        chatgpt_config = {
            'api_key': os.getenv('OPENAI_API_KEY'),
            'model': config.chatgpt_model,
            'max_completion_tokens': config.chatgpt_max_tokens,
            'temperature': config.chatgpt_temperature,
            'timeout': config.chatgpt_timeout,
            'max_retries': config.chatgpt_max_retries,
            'system_prompt': config.system_prompt,
            'user_template': config.user_template
        }
        screener = ChatGPTScreener(chatgpt_config)

        # 3. 初始化 BatchProcessor
        logger.info("初始化批次處理器...")
        batch_processor = BatchProcessor(
            db_adapter=db_adapter,
            screener=screener,
            batch_size=config.batch_size
        )

        # 4. 執行批次處理
        logger.info("開始批次篩選處理...")
        processing_report = batch_processor.process_all_unscreened(
            limit=args.limit,
            dry_run=args.dry_run
        )

        # 5. 顯示最終報告
        if not args.dry_run and processing_report.successful_count > 0:
            # 顯示更新後的統計
            final_stats = db_adapter.get_screening_stats()
            logger.info("更新後統計 - 已篩選: %d, 待篩選: %d",
                       final_stats['screened_count'], final_stats['unscreened_count'])

        logger.info("里程碑三處理完成 - BatchProcessor 整合成功")

    except Exception as e:
        logger.error("處理過程出現錯誤: %s", e)
        raise


def main():
    """主程序入口"""
    try:
        # 解析命令行參數
        args = parse_arguments()

        # 載入配置 (根據模式決定是否驗證 API key)
        config_manager = ConfigManager()
        validate_api_key = not args.stats_only  # stats-only 模式不需要 API key
        config = config_manager.get_config(validate_api_key=validate_api_key)

        # 設置日誌
        logger = setup_logging(config)
        logger.info("Phase 17 LLM篩選模塊啟動")
        logger.info("配置載入完成: DB=%s, Model=%s", config.db_path, config.chatgpt_model)

        # 根據參數執行不同模式
        if args.stats_only:
            show_stats_only(config, logger)
        else:
            # 處理模式已在 get_config() 時驗證過 API key
            main_processing(config, args, logger)

        logger.info("程序執行完成")

    except KeyboardInterrupt:
        print("\n程序被用戶中斷")
        sys.exit(1)
    except Exception as e:
        # 記錄錯誤到錯誤日誌
        error_logger = logging.getLogger('errors')
        error_logger.error("程序執行失敗: %s", str(e), exc_info=True)
        print(f"錯誤: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()