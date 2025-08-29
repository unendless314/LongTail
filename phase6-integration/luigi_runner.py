#!/usr/bin/env python3
"""
Phase 6 Luigi 任務執行器

提供簡化的 CLI 介面來執行 Luigi 工作流：
- 單步任務執行 (step1, step2, step3)
- 完整流程執行 (pipeline)
- 檢查點恢復支援
- 並行執行控制

使用範例:
  python3 luigi_runner.py step1 --input data/input/sample.csv --dry-run
  python3 luigi_runner.py pipeline --input data/input/sample.csv --budget 30
  python3 luigi_runner.py step1 --input data/input/sample.csv --workers 2
"""

import sys
import argparse
import logging
from pathlib import Path

# 載入環境變數
from dotenv import load_dotenv
load_dotenv()

# 添加 src 到路徑
sys.path.append(str(Path(__file__).parent / 'src'))

import luigi
from luigi_tasks import (
    TitleFilterTask,
    ContentCrawlTask, 
    ProjectAnalysisTask,
    Phase6Pipeline
)


def setup_logging(log_level: str = "INFO") -> None:
    """設置日誌"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )


def parse_arguments() -> argparse.Namespace:
    """解析命令列參數"""
    parser = argparse.ArgumentParser(
        description="Phase 6 Luigi 任務執行器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用範例:
  %(prog)s step1 --input data/input/sample.csv --dry-run
  %(prog)s pipeline --input data/input/sample.csv --budget 30 --workers 2
  %(prog)s step2 --input data/input/sample.csv --crawl-strategy requests_only
  %(prog)s step3 --input data/input/sample.csv --min-confidence 0.8
        """
    )
    
    # 子命令
    subparsers = parser.add_subparsers(
        dest='command',
        help='可用的執行命令',
        required=True
    )
    
    # 通用參數
    def add_common_args(subparser):
        subparser.add_argument('--input', '-i', required=True, help='輸入檔案路徑')
        subparser.add_argument('--budget', '-b', type=float, default=50.0, help='API 預算上限 (預設: 50.0)')
        subparser.add_argument('--processing-mode', '-m', choices=['economy', 'balanced', 'precision'], default='balanced', help='處理模式 (預設: balanced)')
        subparser.add_argument('--dry-run', action='store_true', help='模擬執行模式')
        subparser.add_argument('--workers', '-w', type=int, default=1, help='Luigi 工作者數量 (預設: 1)')
        subparser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'], default='INFO', help='日誌級別')
    
    # Step 1: 標題篩選
    step1_parser = subparsers.add_parser('step1', help='執行 Step 1: 標題篩選')
    add_common_args(step1_parser)
    step1_parser.add_argument('--threshold', type=float, default=7.0, help='篩選門檻 (預設: 7.0)')
    step1_parser.add_argument('--batch-size', type=int, help='批量大小')
    
    # Step 2: 內容爬取
    step2_parser = subparsers.add_parser('step2', help='執行 Step 2: 內容爬取 (需要 Step 1 完成)')
    add_common_args(step2_parser)
    step2_parser.add_argument('--crawl-strategy', choices=['crawl4ai_fallback', 'requests_only'], default='crawl4ai_fallback', help='爬取策略')
    step2_parser.add_argument('--max-concurrent', type=int, default=5, help='最大並發數')
    step2_parser.add_argument('--respect-robots', action='store_true', default=True, help='遵守 robots.txt')
    
    # Step 3: 項目分析
    step3_parser = subparsers.add_parser('step3', help='執行 Step 3: 項目分析 (需要 Step 2 完成)')
    add_common_args(step3_parser)
    step3_parser.add_argument('--min-confidence', type=float, default=0.7, help='最小信心度 (預設: 0.7)')
    step3_parser.add_argument('--analysis-batch-size', type=int, default=5, help='分析批量大小')
    step3_parser.add_argument('--no-batching', action='store_true', help='停用批量處理')
    
    # 完整流程
    pipeline_parser = subparsers.add_parser('pipeline', help='執行完整 Phase 6 流程')
    add_common_args(pipeline_parser)
    pipeline_parser.add_argument('--output-format', default='csv,json', help='輸出格式 (預設: csv,json)')
    pipeline_parser.add_argument('--output-directory', default='data/output', help='輸出目錄 (預設: data/output)')
    pipeline_parser.add_argument('--min-confidence-score', type=float, default=0.7, help='最小輸出信心度')
    
    return parser.parse_args()


def create_task(args: argparse.Namespace):
    """根據參數創建對應的任務"""
    common_kwargs = {
        'input_file': args.input,
        'budget': args.budget,
        'processing_mode': args.processing_mode,
        'dry_run': args.dry_run
    }
    
    if args.command == 'step1':
        return TitleFilterTask(
            threshold=args.threshold,
            batch_size=args.batch_size,
            **common_kwargs
        )
    
    elif args.command == 'step2':
        return ContentCrawlTask(
            crawl_strategy=args.crawl_strategy,
            max_concurrent=args.max_concurrent,
            respect_robots=args.respect_robots,
            **common_kwargs
        )
    
    elif args.command == 'step3':
        return ProjectAnalysisTask(
            min_confidence=args.min_confidence,
            analysis_batch_size=args.analysis_batch_size,
            enable_batching=not args.no_batching,
            **common_kwargs
        )
    
    elif args.command == 'pipeline':
        return Phase6Pipeline(
            output_format=args.output_format,
            output_directory=args.output_directory,
            min_confidence_score=args.min_confidence_score,
            **common_kwargs
        )
    
    else:
        raise ValueError(f"不支援的命令: {args.command}")


def run_luigi_task(task, workers: int = 1) -> bool:
    """執行 Luigi 任務"""
    try:
        # Luigi 配置
        luigi_config = {
            'local_scheduler': True,
            'workers': workers,
            'detailed_summary': True
        }
        
        print(f"🚀 開始執行 {task.__class__.__name__}...")
        print(f"  參數: {task.to_str_params()}")
        print(f"  工作者數量: {workers}")
        
        # 執行任務
        result = luigi.build([task], **luigi_config)
        
        if result:
            print(f"✅ 任務執行成功!")
            
            # 顯示輸出檔案位置
            if hasattr(task, 'output'):
                output_path = task.output().path
                print(f"📄 輸出檔案: {output_path}")
        else:
            print(f"❌ 任務執行失敗")
        
        return result
        
    except KeyboardInterrupt:
        print("⛔ 用戶中斷執行")
        return False
    except Exception as e:
        print(f"💥 執行異常: {e}")
        import traceback
        traceback.print_exc()
        return False


def main() -> int:
    """主程式邏輯"""
    args = parse_arguments()
    
    # 設置日誌
    setup_logging(args.log_level)
    
    try:
        # 驗證輸入檔案
        if not Path(args.input).exists():
            print(f"❌ 輸入檔案不存在: {args.input}")
            return 1
        
        # 創建任務
        task = create_task(args)
        
        # 顯示執行資訊
        print("=" * 60)
        print("🎯 Phase 6 Luigi 任務執行器")
        print("=" * 60)
        print(f"命令: {args.command}")
        print(f"輸入檔案: {args.input}")
        print(f"預算: ${args.budget}")
        print(f"處理模式: {args.processing_mode}")
        print(f"模擬模式: {args.dry_run}")
        print("=" * 60)
        
        # 執行任務
        success = run_luigi_task(task, args.workers)
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"💥 程式執行失敗: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())