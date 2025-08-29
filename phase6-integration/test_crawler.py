#!/usr/bin/env python3
"""
爬蟲測試工具

類似 test_prompts.py，提供獨立的爬蟲功能測試，用於：
1. 測試 Crawl4AI 爬蟲功能
2. 驗證網頁內容抓取效果
3. 生成真實內容樣本供 Step 3 開發使用
4. 調試和優化爬蟲配置

使用方法：
  python3 test_crawler.py --url https://example.com
  python3 test_crawler.py --input data/test_outputs/title_analysis_test_*.json
  python3 test_crawler.py --url https://example.com --save-content
"""

import sys
import argparse
import json
import asyncio
from datetime import datetime
from pathlib import Path
from typing import List

# 添加 src 到路徑
sys.path.append(str(Path(__file__).parent / 'src'))

# 載入環境變數
from dotenv import load_dotenv
load_dotenv()

from crawler.crawl4ai_crawler import create_crawler, CrawlerConfig
from core.models import Article

def main():
    parser = argparse.ArgumentParser(description='爬蟲測試工具')
    parser.add_argument('--url', '-u', help='單一 URL 測試')
    parser.add_argument('--input', '-i', help='從 title analysis 結果文件讀取 URLs')
    parser.add_argument('--save-content', '-s', action='store_true', help='保存爬取內容')
    parser.add_argument('--timeout', '-t', type=int, default=30, help='超時時間（秒）')
    parser.add_argument('--max-length', '-m', type=int, default=100000, help='最大內容長度')
    parser.add_argument('--delay', '-d', type=float, default=1.0, help='請求間隔（秒）')
    
    args = parser.parse_args()
    
    if not args.url and not args.input:
        parser.error('必須提供 --url 或 --input 之一')
    
    if args.url and args.input:
        parser.error('不能同時使用 --url 和 --input')
    
    # 運行異步主函數
    asyncio.run(async_main(args))

async def async_main(args):
    print("🕷️ 爬蟲測試工具")
    print(f"⚙️ 設置: timeout={args.timeout}s, max_length={args.max_length}, delay={args.delay}s")
    print("=" * 60)
    
    # 創建爬蟲配置
    config = CrawlerConfig(
        timeout_seconds=args.timeout,
        max_content_length=args.max_length,
        delay_between_requests=args.delay,
        headless=True,
        javascript_enabled=True,
        simulate_user=True,
        magic_mode=True,
    )
    
    crawler = create_crawler(config)
    
    # 獲取 URL 列表
    if args.url:
        urls = [args.url]
        articles = None
    else:
        urls, articles = load_urls_from_analysis(args.input)
    
    print(f"📋 準備爬取 {len(urls)} 個 URL")
    
    # 執行爬取
    start_time = datetime.now()
    
    if len(urls) == 1:
        # 單一 URL
        result = await crawler.crawl_url(urls[0])
        results = [result]
    else:
        # 多個 URL 並發爬取
        results = await crawler.crawl_multiple_urls(urls, articles)
    
    end_time = datetime.now()
    processing_time = (end_time - start_time).total_seconds()
    
    # 顯示結果
    print(f"\n🏆 爬取完成！總時間: {processing_time:.2f}s")
    print_results_summary(results)
    print_detailed_results(results)
    
    # 保存結果
    if args.save_content:
        save_crawl_results(results, articles)
    
    # 顯示統計
    stats = crawler.get_stats()
    print_crawler_stats(stats)

def load_urls_from_analysis(file_path: str) -> tuple:
    """從 title analysis 結果文件載入 URLs"""
    print(f"📁 從分析結果載入 URLs: {file_path}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        urls = []
        articles = []
        
        for article_data in data.get('articles', []):
            # 假設文章數據中有 URL（需要根據實際數據結構調整）
            url = article_data.get('url') or article_data.get('article_url')
            if url:
                urls.append(url)
                # 創建 Article 物件
                article = Article(
                    id=str(len(articles) + 1),
                    title=article_data.get('title', ''),
                    url=url,
                    source=article_data.get('source', ''),
                    publish_time=None,  # title analysis 結果可能沒有時間
                )
                articles.append(article)
        
        print(f"✅ 成功載入 {len(urls)} 個 URL")
        return urls, articles
        
    except Exception as e:
        print(f"❌ 載入分析結果失敗: {e}")
        sys.exit(1)

def print_results_summary(results: List):
    """打印結果摘要"""
    total = len(results)
    successful = sum(1 for r in results if r.success)
    failed = total - successful
    
    if successful > 0:
        avg_response_time = sum(r.response_time for r in results if r.success) / successful
        avg_content_length = sum(r.content_length for r in results if r.success) / successful
        
        print(f"\n📊 結果摘要:")
        print(f"  總數: {total}")
        print(f"  成功: {successful} ({successful/total*100:.1f}%)")
        print(f"  失敗: {failed}")
        print(f"  平均響應時間: {avg_response_time:.2f}s")
        print(f"  平均內容長度: {avg_content_length:.0f} 字符")

def print_detailed_results(results: List):
    """打印詳細結果"""
    print(f"\n📋 詳細結果:")
    print("-" * 80)
    
    for i, result in enumerate(results, 1):
        status = "✅ 成功" if result.success else "❌ 失敗"
        print(f"{i:2d}. {status} [{result.response_time:.2f}s] {result.url}")
        
        if result.success:
            print(f"    標題: {result.title or 'N/A'}")
            print(f"    內容長度: {result.content_length:,} 字符")
            if result.content:
                preview = result.content[:200].replace('\n', ' ')
                print(f"    內容預覽: {preview}...")
        else:
            print(f"    錯誤: {result.error_message}")
        
        print()

def print_crawler_stats(stats: dict):
    """打印爬蟲統計資訊"""
    print(f"\n📈 爬蟲統計:")
    print(f"  總請求數: {stats.get('total_requests', 0)}")
    print(f"  成功請求: {stats.get('successful_requests', 0)}")
    print(f"  失敗請求: {stats.get('failed_requests', 0)}")
    if 'success_rate' in stats:
        print(f"  成功率: {stats['success_rate']*100:.1f}%")
    if 'average_response_time' in stats:
        print(f"  平均響應時間: {stats['average_response_time']:.2f}s")

def save_crawl_results(results: List, articles: List = None):
    """保存爬取結果"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = Path(f"data/crawl_outputs/crawl_test_{timestamp}.json")
    
    # 確保輸出目錄存在
    output_file.parent.mkdir(exist_ok=True)
    
    result_data = {
        'test_info': {
            'timestamp': timestamp,
            'total_urls': len(results),
            'successful_crawls': sum(1 for r in results if r.success),
        },
        'crawl_results': [r.to_dict() for r in results],
    }
    
    # 如果有文章數據，也包含進來
    if articles:
        result_data['articles'] = [
            {
                'id': article.id,
                'title': article.title,
                'url': article.url,
                'source': article.source,
            }
            for article in articles
        ]
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)
    
    print(f"💾 爬取結果已保存: {output_file}")

if __name__ == "__main__":
    main()