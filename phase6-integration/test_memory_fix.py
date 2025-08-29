#!/usr/bin/env python3
"""
測試記憶體修復 - 流式處理功能
"""

import sys
import os
from pathlib import Path
import logging

# 添加 src 到路徑
sys.path.append(str(Path(__file__).parent / 'src'))

from src.core.data_source import DataSourceFactory, DataSourceConfig
from src.core.batch_processor import BatchProcessor, BatchProcessorConfig, ProcessingMode

def test_streaming_processing():
    """測試流式處理功能"""
    print("🧪 測試流式處理功能...")
    
    # 設置日誌
    logging.basicConfig(level=logging.INFO)
    
    # 創建配置
    data_config = DataSourceConfig(
        batch_size=5,  # 小批量測試
        strict_validation=False
    )
    
    batch_config = BatchProcessorConfig(
        processing_mode=ProcessingMode.BALANCED,
        base_batch_size=3  # 更小的批量以觀察流式效果
    )
    
    # 測試資料來源
    input_file = "data/input/examples/sample_articles.csv"
    if not Path(input_file).exists():
        print(f"❌ 測試檔案不存在: {input_file}")
        return False
    
    try:
        # 創建資料來源
        data_source = DataSourceFactory.create_data_source(input_file, data_config)
        print(f"✅ 資料來源建立成功: {data_source.__class__.__name__}")
        
        # 創建批量處理器
        processor = BatchProcessor(batch_config)
        print(f"✅ 批量處理器建立成功")
        
        # 測試流式批量處理
        print("\n🔄 開始流式批量處理測試...")
        total_articles = 0
        batch_count = 0
        
        for batch in processor.create_batches_from_data_source(data_source):
            batch_count += 1
            articles_in_batch = len(batch.articles)
            total_articles += articles_in_batch
            
            print(f"  📦 批次 {batch_count}: {articles_in_batch} 篇文章")
            print(f"     批次 ID: {batch.id}")
            print(f"     累計處理: {total_articles} 篇文章")
            
            # 顯示前兩篇文章標題（驗證資料正確）
            for i, article in enumerate(batch.articles[:2]):
                print(f"       文章 {i+1}: {article.title[:50]}...")
            
            # 限制測試批次數量
            if batch_count >= 5:
                print("     (限制測試，只顯示前5批次)")
                break
        
        print(f"\n✅ 流式處理測試完成:")
        print(f"   總批次數: {batch_count}")
        print(f"   處理文章數: {total_articles}")
        
        # 驗證記憶體效益
        print(f"\n📊 記憶體效益分析:")
        print(f"   DataSource 統計: {data_source.get_stats()}")
        print(f"   批量處理器統計: {processor.get_stats()}")
        
        # 比較與 load_all() 的差異
        print(f"\n🔄 比較測試: 載入所有資料...")
        all_articles = data_source.load_all()
        print(f"   load_all() 載入: {len(all_articles)} 篇文章")
        print(f"   流式處理總計: {total_articles} 篇文章")
        
        if total_articles > 0:
            print(f"   ✅ 流式處理正常工作 (處理了 {total_articles} 篇文章)")
            return True
        else:
            print(f"   ❌ 流式處理異常 (未處理任何文章)")
            return False
            
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    try:
        success = test_streaming_processing()
        if success:
            print("\n🎉 流式處理功能測試通過！")
            sys.exit(0)
        else:
            print("\n❌ 流式處理功能測試失敗")
            sys.exit(1)
    except Exception as e:
        print(f"❌ 測試執行失敗: {e}")
        sys.exit(1)