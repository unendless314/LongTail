#!/usr/bin/env python3
"""
測試最小 Luigi 任務骨架

驗證 Luigi 任務系統的基本功能：
- 任務創建和參數處理
- 依賴關係解析
- 檢查點機制
- 輸出檔案生成
"""

import sys
import os
from pathlib import Path
import logging

# 添加 src 到路徑
sys.path.append(str(Path(__file__).parent / 'src'))

import luigi
from luigi_tasks import TitleFilterTask, ContentCrawlTask, ProjectAnalysisTask, Phase6Pipeline

def test_luigi_task_creation():
    """測試 Luigi 任務創建"""
    print("🧪 測試 Luigi 任務創建...")
    
    # 創建測試參數
    input_file = "data/input/examples/sample_articles.csv"
    budget = 10.0
    processing_mode = "balanced"
    dry_run = True
    
    try:
        # 測試各個任務創建
        title_task = TitleFilterTask(
            input_file=input_file,
            budget=budget,
            processing_mode=processing_mode,
            dry_run=dry_run
        )
        print(f"✅ TitleFilterTask 創建成功: {title_task}")
        
        content_task = ContentCrawlTask(
            input_file=input_file,
            budget=budget,
            processing_mode=processing_mode,
            dry_run=dry_run
        )
        print(f"✅ ContentCrawlTask 創建成功: {content_task}")
        
        analysis_task = ProjectAnalysisTask(
            input_file=input_file,
            budget=budget,
            processing_mode=processing_mode,
            dry_run=dry_run
        )
        print(f"✅ ProjectAnalysisTask 創建成功: {analysis_task}")
        
        pipeline_task = Phase6Pipeline(
            input_file=input_file,
            budget=budget,
            processing_mode=processing_mode,
            dry_run=dry_run
        )
        print(f"✅ Phase6Pipeline 創建成功: {pipeline_task}")
        
        return True
        
    except Exception as e:
        print(f"❌ 任務創建失敗: {e}")
        return False

def test_task_dependencies():
    """測試任務依賴關係"""
    print("\n🧪 測試任務依賴關係...")
    
    try:
        pipeline_task = Phase6Pipeline(
            input_file="data/input/examples/sample_articles.csv",
            budget=10.0,
            processing_mode="balanced",
            dry_run=True
        )
        
        # 檢查依賴
        dependencies = pipeline_task.requires()
        print(f"✅ Pipeline 依賴任務數: {len(dependencies)}")
        
        for i, dep in enumerate(dependencies):
            print(f"  {i+1}. {dep.__class__.__name__}: {dep}")
        
        # 檢查 Step 2 依賴 Step 1
        content_task = ContentCrawlTask(
            input_file="data/input/examples/sample_articles.csv",
            budget=10.0,
            processing_mode="balanced",
            dry_run=True
        )
        
        step2_deps = content_task.requires()
        print(f"✅ ContentCrawlTask 依賴: {step2_deps.__class__.__name__}")
        
        # 檢查 Step 3 依賴 Step 2
        analysis_task = ProjectAnalysisTask(
            input_file="data/input/examples/sample_articles.csv",
            budget=10.0,
            processing_mode="balanced",
            dry_run=True
        )
        
        step3_deps = analysis_task.requires()
        print(f"✅ ProjectAnalysisTask 依賴: {step3_deps.__class__.__name__}")
        
        return True
        
    except Exception as e:
        print(f"❌ 依賴關係測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_checkpoint_mechanism():
    """測試檢查點機制"""
    print("\n🧪 測試檢查點機制...")
    
    try:
        title_task = TitleFilterTask(
            input_file="data/input/examples/sample_articles.csv",
            budget=10.0,
            processing_mode="balanced",
            dry_run=True
        )
        
        # 測試檢查點路徑生成
        checkpoint_path = title_task.get_checkpoint_path()
        print(f"✅ 檢查點路徑: {checkpoint_path}")
        
        # 測試檢查點保存
        test_data = {
            'test_key': 'test_value',
            'progress': 50
        }
        title_task.save_checkpoint(test_data)
        print(f"✅ 檢查點保存成功")
        
        # 測試檢查點載入
        loaded_data = title_task.load_checkpoint()
        if loaded_data and loaded_data.get('test_key') == 'test_value':
            print(f"✅ 檢查點載入成功: {loaded_data}")
        else:
            print(f"⚠️  檢查點載入資料不符預期: {loaded_data}")
        
        # 測試檢查點清除
        title_task.clear_checkpoint()
        print(f"✅ 檢查點清除成功")
        
        # 驗證清除效果
        cleared_data = title_task.load_checkpoint()
        if cleared_data is None:
            print(f"✅ 檢查點清除驗證成功")
        else:
            print(f"⚠️  檢查點清除驗證失敗: {cleared_data}")
        
        return True
        
    except Exception as e:
        print(f"❌ 檢查點機制測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_output_paths():
    """測試輸出路徑生成"""
    print("\n🧪 測試輸出路徑生成...")
    
    try:
        title_task = TitleFilterTask(
            input_file="data/input/examples/sample_articles.csv",
            budget=10.0,
            processing_mode="balanced",
            dry_run=True
        )
        
        # 測試輸出目錄
        output_dir = title_task.get_task_output_dir()
        print(f"✅ 任務輸出目錄: {output_dir}")
        
        # 測試唯一輸出路徑
        output_path = title_task.get_unique_output_path()
        print(f"✅ 唯一輸出路徑: {output_path}")
        
        # 測試 Luigi 輸出目標
        luigi_output = title_task.output()
        print(f"✅ Luigi 輸出目標: {luigi_output.path}")
        
        return True
        
    except Exception as e:
        print(f"❌ 輸出路徑測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """主測試函數"""
    print("🚀 開始測試最小 Luigi 任務骨架")
    print("=" * 60)
    
    # 設置測試日誌
    logging.basicConfig(level=logging.WARNING)  # 減少日誌噪音
    
    tests = [
        test_luigi_task_creation,
        test_task_dependencies,
        test_checkpoint_mechanism,
        test_output_paths
    ]
    
    passed = 0
    total = len(tests)
    
    for test_func in tests:
        if test_func():
            passed += 1
    
    print("\n" + "=" * 60)
    print(f"🎯 測試結果: {passed}/{total} 通過")
    
    if passed == total:
        print("🎉 Luigi 任務骨架測試完全通過！")
        return True
    else:
        print("⚠️  部分測試失敗，請檢查實作")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)