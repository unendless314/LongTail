#!/usr/bin/env python3
"""
策略切換工具 - RSS 監控系統
允許用戶輕鬆切換和比較不同的關鍵字策略
"""

import sys
import os
import subprocess
from pathlib import Path

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))
import config

def list_available_strategies():
    """列出所有可用的策略"""
    strategies_dir = Path(config.STRATEGIES_DIR)
    if not strategies_dir.exists():
        print(f"❌ 策略目錄不存在: {strategies_dir}")
        return []
    
    strategies = []
    for csv_file in strategies_dir.glob("*.csv"):
        strategies.append(csv_file.stem)
    
    return sorted(strategies)

def show_strategy_details(strategy_name):
    """顯示策略的詳細配置"""
    try:
        high, medium, low = config.load_strategy_from_csv(strategy_name)
        
        print(f"\n📊 策略詳情: {strategy_name}")
        print("=" * 50)
        print(f"🔴 高信心關鍵字 ({len(high)}): {', '.join(high[:5])}{'...' if len(high) > 5 else ''}")
        print(f"🟡 中信心關鍵字 ({len(medium)}): {', '.join(medium[:5])}{'...' if len(medium) > 5 else ''}")
        print(f"🟢 低信心關鍵字 ({len(low)}): {', '.join(low[:5])}{'...' if len(low) > 5 else ''}")
        print(f"📈 總關鍵字數量: {len(high) + len(medium) + len(low)}")
        
    except Exception as e:
        print(f"❌ 無法載入策略 {strategy_name}: {e}")

def compare_strategies(strategy1, strategy2):
    """比較兩個策略的差異"""
    try:
        h1, m1, l1 = config.load_strategy_from_csv(strategy1)
        h2, m2, l2 = config.load_strategy_from_csv(strategy2)
        
        print(f"\n🔄 策略比較: {strategy1} vs {strategy2}")
        print("=" * 50)
        
        print(f"高信心關鍵字: {len(h1)} vs {len(h2)} ({len(h2) - len(h1):+d})")
        print(f"中信心關鍵字: {len(m1)} vs {len(m2)} ({len(m2) - len(m1):+d})")
        print(f"低信心關鍵字: {len(l1)} vs {len(l2)} ({len(l2) - len(l1):+d})")
        
        total1 = len(h1) + len(m1) + len(l1)
        total2 = len(h2) + len(m2) + len(l2)
        print(f"總數: {total1} vs {total2} ({total2 - total1:+d})")
        
        # 分析差異
        set1_high = set(h1)
        set2_high = set(h2)
        
        only_in_1 = set1_high - set2_high
        only_in_2 = set2_high - set1_high
        
        if only_in_1:
            print(f"\n僅在 {strategy1} 中的高信心關鍵字: {', '.join(list(only_in_1)[:3])}")
        if only_in_2:
            print(f"僅在 {strategy2} 中的高信心關鍵字: {', '.join(list(only_in_2)[:3])}")
            
    except Exception as e:
        print(f"❌ 比較策略失敗: {e}")

def main():
    if len(sys.argv) < 2:
        print("🎯 RSS 監控系統 - 策略管理工具")
        print("\n用法:")
        print("  python3 switch_strategy.py list                    # 列出所有策略")
        print("  python3 switch_strategy.py show <策略名>           # 顯示策略詳情")
        print("  python3 switch_strategy.py compare <策略1> <策略2>  # 比較兩個策略")
        print("  python3 switch_strategy.py test <策略名>           # 測試策略")
        print("\n策略切換方法:")
        print("  export RSS_STRATEGY=conservative && python3 main.py")
        print("  export RSS_STRATEGY=aggressive && python3 main.py")
        return
    
    command = sys.argv[1].lower()
    
    if command == "list":
        strategies = list_available_strategies()
        print(f"\n📋 可用策略 ({len(strategies)}個):")
        print("=" * 30)
        
        for strategy in strategies:
            marker = "👈 當前" if strategy == config.STRATEGY_NAME else "  "
            try:
                h, m, l = config.load_strategy_from_csv(strategy)
                total = len(h) + len(m) + len(l)
                print(f"{marker} {strategy:12} ({total:2d} 關鍵字)")
            except:
                print(f"{marker} {strategy:12} (載入失敗)")
    
    elif command == "show":
        if len(sys.argv) < 3:
            print("❌ 請指定策略名稱")
            return
        
        strategy_name = sys.argv[2]
        show_strategy_details(strategy_name)
    
    elif command == "compare":
        if len(sys.argv) < 4:
            print("❌ 請指定兩個策略名稱")
            return
        
        strategy1 = sys.argv[2]
        strategy2 = sys.argv[3]
        compare_strategies(strategy1, strategy2)
    
    elif command == "test":
        if len(sys.argv) < 3:
            print("❌ 請指定策略名稱")
            return
        
        strategy_name = sys.argv[2]
        print(f"\n🧪 測試策略: {strategy_name}")
        
        # 設定環境變數並重新載入配置
        os.environ['RSS_STRATEGY'] = strategy_name
        
        # 重新導入配置以載入新策略
        import importlib
        importlib.reload(config)
        
        # 執行單元測試
        try:
            result = subprocess.run(["python3", "test_analysis.py"], 
                                    capture_output=True, text=True, timeout=60)
            print(result.stdout)
            if result.stderr:
                print("警告:", result.stderr)
            if result.returncode != 0:
                print(f"❌ 測試失敗，返回碼: {result.returncode}")
        except subprocess.TimeoutExpired:
            print("❌ 測試超時（60秒）")
        except FileNotFoundError:
            print("❌ 找不到 python3 或 test_analysis.py")
        except Exception as e:
            print(f"❌ 執行測試時發生錯誤: {e}")
    
    else:
        print(f"❌ 未知命令: {command}")
        print("使用 'python3 switch_strategy.py' 查看用法")

if __name__ == "__main__":
    main()