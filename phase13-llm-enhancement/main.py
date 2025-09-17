#!/usr/bin/env python3
# main.py - Phase 13 LLM 內容增強系統 CLI 入口

import sys
import argparse
from pathlib import Path
from typing import Optional

from src.config import ConfigManager, ConfigError
from src.structure_extractor import StructureExtractor
from src.overview_generator import OverviewGenerator
from src.api_processor import APIProcessor


def parse_arguments():
    """解析命令行參數"""
    parser = argparse.ArgumentParser(
        description="Phase 13 - LLM 內容增強系統",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
範例使用:
  python main.py                              # 使用預設配置和路徑
  python main.py custom_input/                # 指定輸入目錄
  python main.py --extract-only               # 僅提取結構，不調用 LLM
  python main.py --generate-csv               # 生成 CSV 格式總覽
  python main.py --verbose                    # 詳細輸出
  python main.py data/batch1/ --generate-csv  # 組合使用
        """
    )

    parser.add_argument(
        "input_dir",
        nargs="?",
        help="輸入目錄路徑（包含 .md 文件），預設使用配置中的路徑"
    )

    parser.add_argument(
        "--config", "-c",
        help="配置文件路徑（預設: config/settings.yaml）"
    )

    parser.add_argument(
        "--extract-only",
        action="store_true",
        help="僅提取結構，不調用 LLM API"
    )

    parser.add_argument(
        "--generate-csv",
        action="store_true",
        help="生成 CSV 格式總覽文件"
    )

    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="詳細輸出（顯示處理細節）"
    )

    return parser.parse_args()


def print_banner():
    """打印程序橫幅"""
    print("=" * 60)
    print("   Phase 13 - LLM 內容增強系統")
    print("   智能內容評估和排序建議工具")
    print("=" * 60)


def print_final_stats(extractor_stats, overview_data, api_result=None):
    """打印最終統計信息"""
    print("\n" + "=" * 50)
    print("=== 處理完成統計 ===")
    print("=" * 50)

    # 文件處理統計
    print(f"文件處理: {extractor_stats.success_count} 成功, {extractor_stats.failed_count} 失敗, "
          f"{extractor_stats.skipped_count} 跳過, {extractor_stats.total_files} 總計 "
          f"({extractor_stats.success_rate:.1f}% 成功率)")

    if extractor_stats.failed_count > 0:
        print(f"失敗文件:")
        for error in extractor_stats.errors:
            print(f"  - {error.filename}: {error.error_type}")

    if extractor_stats.skipped_count > 0:
        print(f"跳過文件數: {extractor_stats.skipped_count}")

    # 總覽生成統計
    if overview_data:
        print(f"生成總覽: {overview_data.total_count} 篇文章")

    # API 統計
    if api_result and api_result["success"]:
        token_stats = api_result["token_stats"]
        print(f"API Token 使用: {token_stats.prompt_tokens:,} prompt + "
              f"{token_stats.completion_tokens:,} completion = {token_stats.total_tokens:,} 總計")

        if api_result["retry_count"] > 0:
            print(f"API 重試次數: {api_result['retry_count']}")

        if api_result["report_path"]:
            print(f"報告輸出: {api_result['report_path']}")
    elif api_result and not api_result["success"]:
        print(f"API 處理失敗: {api_result['error_message']}")


def main():
    """主函數"""
    try:
        # 解析參數
        args = parse_arguments()

        # 打印橫幅
        print_banner()

        # 載入配置
        print("載入配置...")
        config_manager = ConfigManager(args.config)
        config = config_manager.load()

        # 覆蓋配置項目（如果命令行參數指定）
        if args.extract_only:
            config.extract_only = True
        if args.generate_csv:
            config.generate_csv = True

        # 確保目錄存在（傳遞 CLI 輸入目錄覆蓋）
        config_manager.ensure_directories(args.input_dir)

        print(f"使用配置: {config_manager.config_path}")
        print(f"輸入目錄: {args.input_dir or config.input_dir}")
        print(f"輸出目錄: {config.output_dir}")

        # 階段 1: 結構提取
        print("\n" + "-" * 40)
        print("階段 1/3: 提取文章結構")
        print("-" * 40)

        extractor = StructureExtractor(config)
        articles = extractor.extract_all(args.input_dir)
        extractor_stats = extractor.get_stats()

        if not articles:
            print("❌ 沒有成功提取任何文章，程序結束")
            return 1

        print(f"✅ 結構提取完成: {len(articles)} 篇文章")

        # 階段 2: 生成總覽
        print("\n" + "-" * 40)
        print("階段 2/3: 生成內容總覽")
        print("-" * 40)

        generator = OverviewGenerator(config)
        overview_data = generator.generate(articles, extractor_stats)

        # 保存總覽文件
        saved_files = generator.save_all_formats(overview_data)
        print(f"✅ 總覽生成完成:")
        for format_type, file_path in saved_files.items():
            print(f"  - {format_type.upper()}: {file_path}")

        # 如果只需要提取，到此結束
        if config.extract_only:
            print("\n✅ 提取模式完成（未調用 LLM API）")
            print_final_stats(extractor_stats, overview_data)
            return 0

        # 階段 3: API 處理
        print("\n" + "-" * 40)
        print("階段 3/3: LLM API 分析")
        print("-" * 40)

        try:
            processor = APIProcessor(config)

            # 驗證 API 連接（可選）
            if args.verbose:
                print("驗證 API 連接...")
                if not processor.validate_api_connection():
                    print("⚠️  API 連接驗證失敗，但將繼續嘗試處理")

            # 處理 API 調用並保存報告
            api_result = processor.process_and_save(overview_data)

            if api_result["success"]:
                print("✅ LLM 分析完成")
            else:
                print("❌ LLM 分析失敗")
                return 1

        except Exception as e:
            print(f"❌ API 處理階段失敗: {e}")
            if args.verbose:
                import traceback
                traceback.print_exc()
            return 1

        # 打印最終統計
        print_final_stats(extractor_stats, overview_data, api_result)

        print("\n🎉 全部處理完成！")
        return 0

    except ConfigError as e:
        print(f"❌ 配置錯誤: {e}")
        return 1

    except KeyboardInterrupt:
        print("\n❌ 用戶中斷程序")
        return 1

    except Exception as e:
        print(f"❌ 程序執行錯誤: {e}")
        if args and args.verbose:
            import traceback
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())