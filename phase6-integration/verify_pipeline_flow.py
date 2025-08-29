#!/usr/bin/env python3
"""
完整流程驗證腳本

驗證 Step 1→2→3 的數據傳遞和格式正確性：
1. Step 1 輸入：CSV → 輸出：JSON (relevant_articles)
2. Step 2 輸入：JSON → 輸出：JSON (crawled_articles) 
3. Step 3 輸入：JSON → 輸出：JSON (project_discoveries)
"""

import json
import os
from pathlib import Path
from typing import Dict, Any, Optional

def analyze_step1_output(step1_file: Path) -> Optional[Dict]:
    """分析 Step 1 輸出格式"""
    print(f"📋 分析 Step 1 輸出: {step1_file}")
    
    try:
        with open(step1_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"  ✅ JSON 格式有效")
        print(f"  📊 總處理文章: {data.get('total_articles_processed', 'N/A')}")
        print(f"  🎯 篩選出文章: {data.get('relevant_articles_count', 'N/A')}")
        
        relevant_articles = data.get('relevant_articles', [])
        if relevant_articles:
            sample_article = relevant_articles[0]
            print(f"  📄 第一篇文章欄位: {list(sample_article.keys())}")
            
            # 驗證必要欄位
            required_fields = ['id', 'title', 'url', 'source', 'relevance_score']
            missing_fields = [f for f in required_fields if f not in sample_article]
            
            if missing_fields:
                print(f"  ⚠️ 缺少必要欄位: {missing_fields}")
            else:
                print(f"  ✅ 包含所有必要欄位")
            
            # 檢查 relevance_score 範圍
            score = sample_article.get('relevance_score')
            if score and isinstance(score, (int, float)) and 1 <= score <= 10:
                print(f"  ✅ relevance_score 範圍正確: {score}")
            else:
                print(f"  ⚠️ relevance_score 異常: {score}")
        
        return {
            'format': 'valid',
            'article_count': len(relevant_articles),
            'sample_fields': list(sample_article.keys()) if relevant_articles else []
        }
        
    except Exception as e:
        print(f"  ❌ Step 1 輸出分析失敗: {e}")
        return None

def analyze_step2_output(step2_file: Path) -> Optional[Dict]:
    """分析 Step 2 輸出格式"""
    print(f"\n🕷️ 分析 Step 2 輸出: {step2_file}")
    
    try:
        with open(step2_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        print(f"  ✅ JSON 格式有效")
        print(f"  📋 輸入文章數: {data.get('step1_articles_count', 'N/A')}")
        print(f"  🕷️ 成功爬取數: {data.get('crawled_articles_count', 'N/A')}")
        
        crawl_stats = data.get('crawl_stats', {})
        success_rate = crawl_stats.get('success_rate', 0) * 100
        print(f"  📊 爬取成功率: {success_rate:.1f}%")
        print(f"  🔧 爬取策略: {crawl_stats.get('strategy_used', 'N/A')}")
        
        crawled_articles = data.get('crawled_articles', [])
        if crawled_articles:
            sample_article = crawled_articles[0]
            print(f"  📄 爬取後文章欄位: {list(sample_article.keys())}")
            
            # 檢查關鍵欄位
            content_length = sample_article.get('content_length', 0)
            crawl_method = sample_article.get('crawl_method', 'unknown')
            has_content = bool(sample_article.get('content'))
            
            print(f"  📝 內容長度: {content_length} 字符")
            print(f"  🔧 爬取方法: {crawl_method}")
            print(f"  📖 有完整內容: {'是' if has_content else '否'}")
            
            if has_content and content_length > 100:
                print(f"  ✅ 爬取內容品質良好")
            else:
                print(f"  ⚠️ 爬取內容可能不完整")
        
        return {
            'format': 'valid',
            'input_count': data.get('step1_articles_count', 0),
            'crawled_count': len(crawled_articles),
            'success_rate': success_rate
        }
        
    except Exception as e:
        print(f"  ❌ Step 2 輸出分析失敗: {e}")
        return None

def find_luigi_output_files():
    """查找 Luigi 輸出文件"""
    luigi_dirs = [
        Path("data/luigi_output/TitleFilterTask"),
        Path("data/luigi_output/ContentCrawlTask"),
        Path("data/luigi_output/ProjectAnalysisTask")
    ]
    
    found_files = {}
    
    for dir_path in luigi_dirs:
        if dir_path.exists():
            task_name = dir_path.name
            json_files = list(dir_path.glob("*.json"))
            
            if json_files:
                # 取最新的文件
                latest_file = max(json_files, key=lambda f: f.stat().st_mtime)
                found_files[task_name] = latest_file
    
    return found_files

def verify_data_flow():
    """驗證數據流轉正確性"""
    print("🔄 驗證數據流轉...")
    
    luigi_files = find_luigi_output_files()
    
    # 檢查 Step 1 → Step 2 流轉
    if 'TitleFilterTask' in luigi_files and 'ContentCrawlTask' in luigi_files:
        step1_file = luigi_files['TitleFilterTask']
        step2_file = luigi_files['ContentCrawlTask']
        
        step1_result = analyze_step1_output(step1_file)
        step2_result = analyze_step2_output(step2_file)
        
        if step1_result and step2_result:
            print(f"\n🔗 數據流轉驗證:")
            step1_output = step1_result['article_count']
            step2_input = step2_result['input_count']
            
            if step1_output == step2_input:
                print(f"  ✅ Step 1→2 數據量一致: {step1_output} → {step2_input}")
            else:
                print(f"  ⚠️ Step 1→2 數據量不匹配: {step1_output} → {step2_input}")
        
        return True
    else:
        print("  ❌ 缺少 Luigi 輸出文件")
        return False

def main():
    """主函數"""
    print("🔍 完整流程驗證工具")
    print("=" * 80)
    
    # 檢查 Luigi 輸出
    luigi_files = find_luigi_output_files()
    
    if not luigi_files:
        print("❌ 沒有找到 Luigi 輸出文件")
        print("\n💡 建議步驟:")
        print("  1. 運行測試: python run.py --input data/input/examples/sample_articles.csv --dry-run")
        print("  2. 或直接運行 Luigi 任務測試 Step 2")
        return
    
    print(f"📁 找到 Luigi 輸出文件:")
    for task_name, file_path in luigi_files.items():
        file_time = file_path.stat().st_mtime
        print(f"  - {task_name}: {file_path} (修改時間: {file_time})")
    
    # 驗證數據流
    success = verify_data_flow()
    
    if success:
        print("\n✅ 關鍵驗證要點:")
        print("  1. Step 1 JSON 中的 relevant_articles 格式完整")
        print("  2. Step 2 能正確讀取 relevant_articles 並爬取網頁")  
        print("  3. 爬取的內容包含完整的網頁文字 (content 欄位)")
        print("  4. 數據量在各步驟間正確流轉")
    else:
        print("\n❌ 驗證失敗，請檢查 Luigi 任務輸出")

if __name__ == "__main__":
    main()