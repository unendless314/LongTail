#!/usr/bin/env python3
"""
Phase 17 LLM篩選模塊 - 完整測試套件
運行所有單元測試並生成測試報告
"""

import sys
import time
from pathlib import Path

# 添加 src 目錄到 Python path
sys.path.append(str(Path(__file__).parent / "src"))

# 導入所有測試模塊
import test_components
import test_batch_processor
import test_config_manager


def run_test_suite():
    """運行完整測試套件"""
    print("Phase 17 LLM篩選模塊 - 完整測試套件")
    print("=" * 60)
    print(f"開始時間: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    test_modules = [
        ("核心組件測試", test_components),
        ("BatchProcessor 測試", test_batch_processor),
        ("ConfigManager 測試", test_config_manager)
    ]

    results = []
    total_start_time = time.time()

    for module_name, module in test_modules:
        print(f"\n🔍 執行 {module_name}...")
        start_time = time.time()

        try:
            success = module.main()
            end_time = time.time()
            duration = end_time - start_time

            results.append({
                'name': module_name,
                'success': success,
                'duration': duration
            })

            status = "✅ 通過" if success else "❌ 失敗"
            print(f"{status} - {module_name} (耗時: {duration:.2f}s)")

        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            results.append({
                'name': module_name,
                'success': False,
                'duration': duration,
                'error': str(e)
            })
            print(f"❌ 失敗 - {module_name} (異常: {e})")

    # 生成測試報告
    total_duration = time.time() - total_start_time
    generate_test_report(results, total_duration)

    # 返回整體測試結果
    return all(result['success'] for result in results)


def generate_test_report(results, total_duration):
    """生成測試報告"""
    print("\n" + "=" * 60)
    print("📊 測試報告總結")
    print("=" * 60)

    passed_count = sum(1 for r in results if r['success'])
    total_count = len(results)

    print(f"總測試模塊: {total_count}")
    print(f"通過模塊: {passed_count}")
    print(f"失敗模塊: {total_count - passed_count}")
    print(f"成功率: {passed_count/total_count*100:.1f}%")
    print(f"總耗時: {total_duration:.2f}秒")

    print("\n📋 詳細結果:")
    for result in results:
        status = "✅" if result['success'] else "❌"
        name = result['name']
        duration = result['duration']

        if result['success']:
            print(f"{status} {name:<25} ({duration:.2f}s)")
        else:
            error = result.get('error', '測試失敗')
            print(f"{status} {name:<25} ({duration:.2f}s) - {error}")

    # 整體評估
    if passed_count == total_count:
        print("\n🎉 所有測試通過！代碼品質良好，可以進行下一階段開發。")
        print("\n📋 建議下一步:")
        print("  - 進行真實 API 調用測試 (需要 OpenAI API key)")
        print("  - 準備人工標註樣本進行準確率驗證")
        print("  - 更新項目文檔和部署指南")
    else:
        print(f"\n⚠️ 有 {total_count - passed_count} 個測試模塊失敗，請檢查並修復問題。")
        print("\n🔧 建議修復步驟:")
        for result in results:
            if not result['success']:
                print(f"  - 檢查 {result['name']} 的實現")

    print("\n" + "=" * 60)


def main():
    """主程序入口"""
    try:
        success = run_test_suite()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ 測試被用戶中斷")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ 測試套件執行失敗: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()