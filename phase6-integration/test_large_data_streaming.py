#!/usr/bin/env python3
"""
測試大資料量流式處理 - 記憶體效益驗證
"""

import sys
import os
import psutil
import time
from pathlib import Path
import logging

# 添加 src 到路徑
sys.path.append(str(Path(__file__).parent / 'src'))

from src.core.data_source import DataSourceFactory, DataSourceConfig
from src.core.batch_processor import BatchProcessor, BatchProcessorConfig, ProcessingMode

def get_memory_usage():
    """獲取當前記憶體使用量 (MB)"""
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024

def test_large_data_streaming():
    """測試大資料量流式處理的記憶體效益"""
    print("🧪 測試大資料量流式處理記憶體效益...")
    
    # 設置日誌
    logging.basicConfig(level=logging.WARNING)  # 減少日誌噪音
    
    # 大檔案測試
    input_file = "all_projects_2025-08-28.csv"
    if not Path(input_file).exists():
        print(f"❌ 大資料測試檔案不存在: {input_file}")
        return False
    
    print(f"📂 測試檔案: {input_file}")
    
    # 記錄初始記憶體
    initial_memory = get_memory_usage()
    print(f"🔍 初始記憶體使用: {initial_memory:.2f} MB")
    
    try:
        # === 測試 1: 傳統 load_all() 方式 ===
        print(f"\n📊 測試 1: 傳統 load_all() 方式...")
        
        data_config = DataSourceConfig(batch_size=1000, strict_validation=False)
        data_source_1 = DataSourceFactory.create_data_source(input_file, data_config)
        
        start_time = time.time()
        before_loadall = get_memory_usage()
        
        all_articles = data_source_1.load_all()
        
        after_loadall = get_memory_usage()
        loadall_time = time.time() - start_time
        
        print(f"   ✅ 載入完成: {len(all_articles)} 篇文章")
        print(f"   📈 記憶體增加: {after_loadall - before_loadall:.2f} MB")
        print(f"   ⏱️  載入時間: {loadall_time:.2f} 秒")
        
        # === 測試 2: 流式處理方式 ===
        print(f"\n🔄 測試 2: 流式處理方式...")
        
        batch_config = BatchProcessorConfig(
            processing_mode=ProcessingMode.ECONOMY,  # 使用大批量
            base_batch_size=50
        )
        
        # 重新創建以清除快取
        data_source_2 = DataSourceFactory.create_data_source(input_file, data_config) 
        processor = BatchProcessor(batch_config)
        
        start_time = time.time()
        before_streaming = get_memory_usage()
        peak_memory = before_streaming
        
        total_processed = 0
        batch_count = 0
        
        # 流式處理並監控記憶體
        for batch in processor.create_batches_from_data_source(data_source_2):
            batch_count += 1
            total_processed += len(batch.articles)
            
            # 監控記憶體使用高峰
            current_memory = get_memory_usage()
            peak_memory = max(peak_memory, current_memory)
            
            # 定期報告進度
            if batch_count % 20 == 0:
                print(f"     處理進度: {total_processed} 篇文章，當前記憶體: {current_memory:.2f} MB")
            
            # 模擬處理時間（清理 batch 引用）
            del batch
            
            # 限制測試批次避免過長等待
            if batch_count >= 100:  # 只測試前 100 批次
                print(f"     (限制測試，處理前100批次)")
                break
        
        streaming_time = time.time() - start_time
        
        print(f"   ✅ 流式處理完成: {total_processed} 篇文章（{batch_count} 批次）")
        print(f"   📊 記憶體峰值: {peak_memory - before_streaming:.2f} MB")
        print(f"   ⏱️  處理時間: {streaming_time:.2f} 秒")
        
        # === 記憶體效益分析 ===
        print(f"\n📈 記憶體效益分析:")
        loadall_memory_cost = after_loadall - before_loadall
        streaming_memory_cost = peak_memory - before_streaming
        
        print(f"   load_all() 記憶體成本: {loadall_memory_cost:.2f} MB")
        print(f"   流式處理記憶體成本: {streaming_memory_cost:.2f} MB")
        
        if loadall_memory_cost > streaming_memory_cost:
            savings = loadall_memory_cost - streaming_memory_cost
            savings_percent = (savings / loadall_memory_cost) * 100
            print(f"   💚 記憶體節省: {savings:.2f} MB ({savings_percent:.1f}%)")
            
            if savings_percent > 30:  # 至少節省 30% 記憶體才算成功
                print(f"   🎉 流式處理顯著節省記憶體！")
                return True
            else:
                print(f"   ⚠️  記憶體節省效果有限")
                return False
        else:
            print(f"   ⚠️  流式處理記憶體使用反而較高")
            return False
            
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        # 清理
        final_memory = get_memory_usage()
        print(f"\n🔍 最終記憶體使用: {final_memory:.2f} MB")

if __name__ == "__main__":
    try:
        success = test_large_data_streaming()
        if success:
            print("\n🎉 大資料量流式處理記憶體效益測試通過！")
            sys.exit(0)
        else:
            print("\n❌ 記憶體效益測試未達預期")
            sys.exit(1)
    except Exception as e:
        print(f"❌ 測試執行失敗: {e}")
        sys.exit(1)