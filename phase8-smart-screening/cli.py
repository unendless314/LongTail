#!/usr/bin/env python3
"""
Phase 8 智能篩選系統 - 主要 CLI 入口點
提供用戶友好的命令行介面來管理整個篩選流程
"""

import sys
import argparse
from pathlib import Path
import logging

# 添加 src 目錄到 Python 路徑
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from batch_processor import create_batch_processor, InteractiveBatchController
except ImportError as e:
    print(f"❌ 無法導入批次處理模組: {e}")
    print("請確認 src/ 目錄結構完整")
    sys.exit(1)


def show_system_info():
    """顯示系統資訊"""
    print("🎯 Phase 8 智能篩選系統")
    print("=" * 50)
    print("📋 功能:")
    print("  • 階段1: 基於標題的快速語意篩選")
    print("  • 階段2: 基於內容的深度項目分析 (開發中)")
    print("  • 批次處理: 用戶控制的批次管理")
    print("  • 統計分析: 詳細的篩選效果評估")
    print("\n🔧 技術特性:")
    print("  • 成本優化: 200 tokens/篇 (階段1)")
    print("  • 高效處理: 50篇/批次, 2-3分鐘")
    print("  • 多 LLM 支援: OpenAI, Claude, Mock")
    print("  • 容錯設計: 單文章失敗不影響批次")
    print("\n📚 使用說明:")
    print("  1. 初始化: python3 scripts/init_database.py")
    print("  2. 收集RSS: python3 scripts/fetch_all.py") 
    print("  3. 執行篩選: python3 cli.py")
    print()


def check_prerequisites(db_path: str = ""):
    """檢查運行前提條件"""
    issues = []
    
    # 如果沒有指定資料庫路徑，使用配置
    if not db_path:
        try:
            from config import config
            storage_config = config.get_storage_config()
            db_path = storage_config['database_path']
        except:
            db_path = "data/index.db"  # 備用預設值
    
    # 檢查資料庫
    if not Path(db_path).exists():
        issues.append(f"資料庫檔案不存在: {db_path}")
        issues.append("解決方案: python3 scripts/init_database.py")
    
    # 檢查 RSS 資料源
    raw_base = Path("raw-base")
    if not raw_base.exists():
        issues.append("RSS 資料源目錄不存在: raw-base/")
        issues.append("解決方案: 確認 raw-base/ 目錄和 RAW.opml 檔案存在")
    
    return issues


def run_quick_status(db_path: str = ""):
    """快速狀態檢查"""
    try:
        processor = create_batch_processor(db_path, 'mock', "")
        status = processor.get_system_status()
        
        print("📊 系統快速狀態")
        print(f"   總文章: {status['total_articles']:,} 篇")
        print(f"   階段1: {status['stage1']['completed']:,} 已處理, {status['stage1']['pending']:,} 待處理")
        
        if status['stage1']['results_distribution']:
            relevant = status['stage1']['results_distribution'].get('relevant', 0)
            print(f"   相關文章: {relevant} 篇")
        
        print(f"   階段2候選: {status['stage2']['candidates']} 篇")
        
        # 推薦操作
        recommendation = processor.recommend_next_action()
        priority_icons = {'high': '🔥', 'medium': '⚡', 'low': '💡'}
        icon = priority_icons.get(recommendation['priority'], '📝')
        print(f"\n{icon} 建議: {recommendation['message']}")
        
    except Exception as e:
        print(f"❌ 狀態檢查失敗: {e}")


def main():
    """主函數"""
    parser = argparse.ArgumentParser(
        description='Phase 8 智能篩選系統',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用範例:
  python3 cli.py                    # 啟動互動模式  
  python3 cli.py --info             # 顯示系統資訊
  python3 cli.py --status           # 快速狀態檢查
  python3 cli.py --llm openai       # 使用 OpenAI API
  python3 cli.py --db custom.db     # 指定資料庫檔案
        """
    )
    
    parser.add_argument('--db', default='', 
                       help='資料庫檔案路徑 (預設: 從配置檔案讀取)')
    parser.add_argument('--llm', choices=['openai', 'claude', 'mock'], 
                       default='mock',
                       help='LLM 提供商 (預設: mock)')
    parser.add_argument('--api-key', 
                       help='API 金鑰 (覆蓋配置檔案設定)')
    parser.add_argument('--info', action='store_true',
                       help='顯示系統資訊')
    parser.add_argument('--status', action='store_true',
                       help='快速狀態檢查')
    parser.add_argument('--check', action='store_true',
                       help='檢查運行前提條件')
    parser.add_argument('--setup-keys', action='store_true',
                       help='設定 API keys')
    
    args = parser.parse_args()

    # Initialize logging early
    try:
        # Late import to avoid path issues during module load
        from utils.logging_setup import setup_logging
        setup_logging()
        logging.getLogger(__name__).debug("CLI logging initialized")
    except Exception:
        # Best effort; do not crash CLI on logging setup failure
        pass
    
    # 處理 API key 設定
    if args.setup_keys:
        try:
            from config import setup_api_keys
            setup_api_keys()
            return
        except ImportError:
            print("❌ 無法導入配置模組")
            return

    # 處理資訊顯示
    if args.info:
        show_system_info()
        return
    
    # 處理前提條件檢查
    if args.check:
        print("🔍 檢查運行前提條件...")
        issues = check_prerequisites(args.db)
        
        if issues:
            print("⚠️  發現以下問題:")
            for issue in issues:
                print(f"   • {issue}")
        else:
            print("✅ 所有前提條件滿足")
        return
    
    # 處理快速狀態
    if args.status:
        run_quick_status(args.db)
        return
    
    # 主要互動模式
    try:
        print("🚀 啟動 Phase 8 智能篩選系統...\n")
        
        # 檢查前提條件
        issues = check_prerequisites(args.db)
        if issues:
            print("⚠️  前提條件檢查失敗:")
            for issue in issues:
                print(f"   • {issue}")
            print("\n💡 使用 --check 查看詳細問題，或運行建議的解決方案")
            return
        
        # 初始化系統
        print("⚙️  初始化批次處理系統...")
        batch_processor = create_batch_processor(args.db, args.llm, args.api_key or "")
        
        print("✅ 系統初始化完成")
        print(f"📁 資料庫: {args.db}")
        print(f"🤖 LLM 提供商: {args.llm}")
        
        # 顯示 LLM 提醒
        if args.llm in ['openai', 'claude']:
            print(f"\n⚠️  使用 {args.llm.upper()} API 將產生實際費用")
            print("💰 建議先使用 mock 模式測試流程")
        
        print("\n" + "="*60)
        
        # 啟動互動控制器
        controller = InteractiveBatchController(batch_processor)
        controller.run_interactive_processing()
        
    except KeyboardInterrupt:
        print("\n\n👋 系統被用戶中斷，再見！")
    except FileNotFoundError as e:
        print(f"\n❌ 檔案錯誤: {e}")
        print("💡 請先運行: python3 scripts/init_database.py")
    except ImportError as e:
        print(f"\n❌ 模組導入錯誤: {e}")
        print("💡 請確認所有相依模組已正確安裝")
    except Exception as e:
        print(f"\n❌ 系統啟動失敗: {e}")
        print("🐛 詳細錯誤資訊:")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
