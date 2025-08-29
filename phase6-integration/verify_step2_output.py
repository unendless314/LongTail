#!/usr/bin/env python3
"""
完整三步驟流程驗證腳本

檢查 Step 1→2→3 完整流程的輸出結果：
- Step 1: AI 標題篩選（全量分析）
- Step 2: 智能網頁爬取（選擇性爬取）  
- Step 3: 項目深度分析（基於完整網頁內容）
"""

import json
import os
from pathlib import Path

def find_latest_step2_output():
    """查找最新的 Step 2 輸出文件"""
    output_dir = Path("data/luigi_output/ContentCrawlTask")
    
    if not output_dir.exists():
        print(f"❌ 輸出目錄不存在: {output_dir}")
        return None
    
    # 查找所有 ContentCrawlTask 輸出文件
    output_files = list(output_dir.glob("ContentCrawlTask_*_content.json"))
    
    if not output_files:
        print(f"❌ 沒有找到 Step 2 輸出文件")
        return None
    
    # 返回最新的文件
    latest_file = max(output_files, key=lambda f: f.stat().st_mtime)
    return latest_file

def analyze_step2_output(output_file):
    """分析 Step 2 輸出文件內容"""
    print(f"📁 分析文件: {output_file}")
    print(f"📅 文件時間: {output_file.stat().st_mtime}")
    print(f"📏 文件大小: {output_file.stat().st_size} bytes")
    print("=" * 80)
    
    try:
        with open(output_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 基本統計
        print(f"📊 基本統計:")
        print(f"  - 輸入文章數: {data.get('step1_articles_count', 'N/A')}")
        print(f"  - 成功爬取數: {data.get('crawled_articles_count', 'N/A')}")
        print(f"  - 成功率: {data.get('crawl_stats', {}).get('success_rate', 'N/A')}")
        print(f"  - 爬取策略: {data.get('crawl_stats', {}).get('strategy_used', 'N/A')}")
        print(f"  - 執行時間: {data.get('timestamp', 'N/A')}")
        
        crawled_articles = data.get('crawled_articles', [])
        if crawled_articles:
            print(f"\n📋 爬取結果樣本 (前3篇):")
            for i, article in enumerate(crawled_articles[:3]):
                print(f"\n  📄 文章 {i+1}:")
                print(f"    標題: {article.get('title', 'N/A')}")
                print(f"    URL: {article.get('url', 'N/A')}")
                print(f"    來源: {article.get('source', 'N/A')}")
                print(f"    爬取方法: {article.get('crawl_method', 'N/A')}")
                print(f"    內容長度: {article.get('content_length', 0)} 字符")
                
                # 顯示內容片段（前200字符）
                content = article.get('content', '')
                if content:
                    preview = content[:200].replace('\n', ' ')
                    print(f"    內容預覽: {preview}...")
                else:
                    print(f"    內容預覽: [無內容]")
                
                # 元數據
                metadata = article.get('extraction_metadata', {})
                print(f"    HTTP狀態: {metadata.get('status_code', 'N/A')}")
                print(f"    頁面標題: {metadata.get('title', 'N/A')}")
                print(f"    鏈接數量: {metadata.get('links_count', 0)}")
        
        # 方法統計
        if crawled_articles:
            methods = {}
            for article in crawled_articles:
                method = article.get('crawl_method', 'unknown')
                methods[method] = methods.get(method, 0) + 1
            
            print(f"\n🔧 爬取方法統計:")
            for method, count in methods.items():
                print(f"  - {method}: {count} 篇")
        
        return True
        
    except Exception as e:
        print(f"❌ 分析失敗: {e}")
        return False

def main():
    """主函數"""
    print("🔍 三步驟流程驗證工具")
    print("=" * 80)
    
    # 先檢查是否有 E2E 測試結果
    print("💡 建議運行順序:")
    print("  1. 先運行完整流程測試: python run.py --input data/input/examples/sample_articles.csv --dry-run")
    print("  2. 檢查各步驟的實際輸出質量")
    print("\n📂 各步驟輸出位置:")
    print("  - E2E 測試日志: data/logs/phase6_YYYYMMDD_HHMMSS.log")
    print("  - Luigi 輸出: data/luigi_output/ContentCrawlTask/")
    print("\n🎯 核心驗證點:")
    print("  Step 1: 標題篩選準確性（只有高價值文章進入 Step 2）")
    print("  Step 2: 網頁內容完整性（Markdown 格式，AI 友好）")
    print("  Step 3: 項目分析深度（基於完整網頁內容 vs 僅標題）")
    
    # 查找輸出文件
    latest_file = find_latest_step2_output()
    if latest_file:
        print(f"\n📁 找到 Luigi 輸出文件: {latest_file}")
        success = analyze_step2_output(latest_file)
    else:
        print("\n⚠️ 沒有找到 Luigi 輸出文件")
        print("   建議先運行 E2E 測試查看完整流程日志")

if __name__ == "__main__":
    main()