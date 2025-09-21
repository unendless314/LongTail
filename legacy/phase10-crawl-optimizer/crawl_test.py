#!/usr/bin/env python3
"""
Phase 10 極簡爬蟲過濾測試器

核心功能：
- 從 Phase 8 隨機抽樣 URLs
- 對每個 URL 執行雙重爬取：raw + filtered
- 輸出結果到 results/raw/ 和 results/filtered/
- 手動對比決定最佳過濾參數
"""

import os
import asyncio
import argparse
import re
import logging
from pathlib import Path
 
from datetime import datetime
from typing import List, Optional

# 載入環境變數
from dotenv import load_dotenv
load_dotenv()

# 配置常量 (從環境變數讀取，提供合理預設值)
CRAWLER_HEADLESS = os.getenv('CRAWLER_HEADLESS', 'true').lower() == 'true'
CRAWLER_VERBOSE = os.getenv('CRAWLER_VERBOSE', 'false').lower() == 'true'
CRAWLER_TIMEOUT = int(os.getenv('CRAWLER_TIMEOUT', '30'))
DEFAULT_SAMPLE_SIZE = int(os.getenv('DEFAULT_SAMPLE_SIZE', '10'))
OUTPUT_RAW_DIR = os.getenv('OUTPUT_RAW_DIR', 'results/raw')
OUTPUT_FILTERED_DIR = os.getenv('OUTPUT_FILTERED_DIR', 'results/filtered')
FILENAME_MAX_LENGTH = int(os.getenv('FILENAME_MAX_LENGTH', '50'))
TITLE_DISPLAY_LENGTH = int(os.getenv('TITLE_DISPLAY_LENGTH', '50'))
TITLE_DETAIL_LENGTH = int(os.getenv('TITLE_DETAIL_LENGTH', '70'))
ERROR_MESSAGE_LENGTH = int(os.getenv('ERROR_MESSAGE_LENGTH', '100'))
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
# 併發度（每位工作者各自重用一個 crawler）
DEFAULT_CONCURRENCY = int(os.getenv('CONCURRENCY', '4'))

# 動態內容處理配置
DELAY_BEFORE_RETURN_HTML = float(os.getenv('DELAY_BEFORE_RETURN_HTML', '2.0'))
PAGE_TIMEOUT = int(os.getenv('PAGE_TIMEOUT', '60000'))
SCAN_FULL_PAGE = os.getenv('SCAN_FULL_PAGE', 'false').lower() == 'true'
WAIT_FOR_IMAGES = os.getenv('WAIT_FOR_IMAGES', 'false').lower() == 'true'

# 載入本地模組
from models import URLRecord, CrawlResult
from sqlite_reader import SQLiteReader
from filter_config import FILTER_PARAMS
from strategies import get_url_strategies, get_selector_priority_groups
from quality import evaluate_content_quality
from run_config import get_fast_params, get_js_params
from output_utils import build_file_path, add_file_header


class CrawlTester:
    """雙重爬取測試器"""
    
    def __init__(self):
        self.setup_logging()
        self.setup_output_dirs()
        self._logger = logging.getLogger('phase10.crawl_tester')
        
    def setup_logging(self):
        """設定日誌"""
        log_level = getattr(logging, LOG_LEVEL.upper(), logging.INFO)
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )
        
    def setup_output_dirs(self):
        """建立輸出目錄"""
        Path(OUTPUT_RAW_DIR).mkdir(parents=True, exist_ok=True)
        Path(OUTPUT_FILTERED_DIR).mkdir(parents=True, exist_ok=True)
        print(f"📁 輸出目錄已準備：{OUTPUT_RAW_DIR}/, {OUTPUT_FILTERED_DIR}/")
        
    def set_crawler(self, crawler):
        """注入共用的 crawler（由外部建立與管理其生命週期）"""
        self._crawler = crawler

    async def crawl_url(self, url_record: URLRecord) -> tuple[CrawlResult, CrawlResult]:
        """
        對單一 URL 執行雙重爬取
        
        Returns:
            (raw_result, filtered_result) 元組
        """
        try:
            # 若外部已注入共用 crawler，直接使用；否則建立一次性 crawler
            crawler = getattr(self, "_crawler", None)
            if crawler is None:
                import crawl4ai
                async with crawl4ai.AsyncWebCrawler(
                    headless=CRAWLER_HEADLESS,
                    verbose=CRAWLER_VERBOSE,
                    page_timeout=PAGE_TIMEOUT
                ) as _temp:
                    return await self._crawl_both(_temp, url_record)
            else:
                return await self._crawl_both(crawler, url_record)

        except Exception as e:
            self._logger.error(f"URL {url_record.id} 爬取失敗: {e}")
            # 返回失敗結果
            error_result = CrawlResult(
                url_record=url_record,
                content_type="error",
                markdown_content="",
                success=False,
                file_path="",
                error_message=str(e)
            )
            return error_result, error_result
    
    async def _crawl_both(self, crawler, url_record: URLRecord) -> tuple[CrawlResult, CrawlResult]:
        """在指定 crawler 下執行 raw 與 filtered 兩次爬取並返回結果"""
        # Raw 爬取
        raw_result = await self._crawl_and_save(
            crawler, url_record, "raw", {}
        )

        # Filtered 爬取 - 合併環境變數配置
        filtered_params = FILTER_PARAMS.copy()
        filtered_params.update({
            'delay_before_return_html': DELAY_BEFORE_RETURN_HTML,
            'scan_full_page': SCAN_FULL_PAGE,
            'wait_for_images': WAIT_FOR_IMAGES
        })

        filtered_result = await self._crawl_and_save(
            crawler, url_record, "filtered", filtered_params
        )

        return raw_result, filtered_result

    async def _crawl_and_save(self, crawler, url_record: URLRecord, 
                              content_type: str, params: dict) -> CrawlResult:
        """執行智能自適應爬取並保存結果"""
        try:
            original_url = url_record.url
            self._logger.debug(f"開始爬取 {content_type}: {original_url}")
            
            if content_type == "raw":
                # Raw 爬取：嘗試多種 URL 策略，選擇最佳結果
                result = await self._adaptive_raw_crawl(crawler, original_url)
            else:
                # Filtered 爬取：智能兩階段策略
                result = await self._smart_filtered_crawl(crawler, original_url, params)
            
            if not result:
                raise Exception("All crawling strategies failed")
            
            if result.success and result.markdown:
                # 生成檔案路徑
                file_path = build_file_path(
                    url_record, content_type, OUTPUT_RAW_DIR, OUTPUT_FILTERED_DIR, FILENAME_MAX_LENGTH
                )
                
                # 添加檔案頭部資訊
                content = add_file_header(url_record, content_type, result.markdown)
                
                # 保存檔案
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                print(f"✅ {content_type.upper():>8}: {url_record.id} - {url_record.title[:TITLE_DISPLAY_LENGTH]}...")
                
                return CrawlResult(
                    url_record=url_record,
                    content_type=content_type,
                    markdown_content=result.markdown,
                    success=True,
                    file_path=file_path
                )
            else:
                print(f"❌ {content_type.upper():>8}: {url_record.id} - 爬取失敗 ({result.status_code if hasattr(result, 'status_code') else 'unknown'})")
                
                return CrawlResult(
                    url_record=url_record,
                    content_type=content_type,
                    markdown_content="",
                    success=False,
                    file_path="",
                    error_message=f"Crawl failed: {result.status_code if hasattr(result, 'status_code') else 'unknown error'}"
                )
                
        except Exception as e:
            print(f"💥 {content_type.upper():>8}: {url_record.id} - 異常: {str(e)[:ERROR_MESSAGE_LENGTH]}...")
            
            return CrawlResult(
                url_record=url_record,
                content_type=content_type,
                markdown_content="",
                success=False,
                file_path="",
                error_message=str(e)
            )
    
    async def _adaptive_raw_crawl(self, crawler, original_url: str):
        """自適應 Raw 爬取：嘗試多種策略，選擇最佳結果"""
        strategies = get_url_strategies(original_url)
        
        for strategy_name, url in strategies:
            try:
                self._logger.debug(f"嘗試策略 {strategy_name}: {url}")
                result = await crawler.arun(url=url)
                
                if result.success and result.markdown:
                    quality_score = evaluate_content_quality(result.markdown)
                    self._logger.debug(f"策略 {strategy_name} 品質分數: {quality_score}")
                    
                    if quality_score >= 0.6:  # 品質門檻
                        self._logger.info(f"使用策略 {strategy_name} (品質: {quality_score:.2f})")
                        return result
            except Exception as e:
                self._logger.debug(f"策略 {strategy_name} 失敗: {e}")
        
        return None
    
    async def _smart_filtered_crawl(self, crawler, original_url: str, params: dict):
        """智能 Filtered 爬取：V1 選擇器優先級系統"""
        from crawl4ai import CrawlerRunConfig
        
        # 階段1：選擇器優先級測試（V1 核心系統）
        fast_params = get_fast_params(params)
        selector_groups = get_selector_priority_groups()
        
        for group_name, selectors in selector_groups:
            try:
                self._logger.debug(f"測試選擇器組 {group_name}: {selectors}")
                
                # 複製參數並設置當前選擇器
                test_params = fast_params.copy()
                test_params['target_elements'] = selectors
                
                config = CrawlerRunConfig(**test_params)
                result = await crawler.arun(url=original_url, config=config)
                
                if result.success and result.markdown:
                    quality_score = evaluate_content_quality(result.markdown)
                    self._logger.debug(f"選擇器組 {group_name} 品質: {quality_score:.2f}")
                    
                    if quality_score >= 0.7:  # V1 品質門檻
                        self._logger.info(f"選擇器成功 {group_name} (品質: {quality_score:.2f})")
                        return result
                        
            except Exception as e:
                self._logger.debug(f"選擇器組 {group_name} 失敗: {e}")
        
        # 階段2：URL 策略備用（品質門檻降低）
        self._logger.debug("選擇器策略品質不佳，嘗試 URL 策略")
        strategies = get_url_strategies(original_url)
        
        for strategy_name, url in strategies:
            try:
                self._logger.debug(f"URL策略 {strategy_name}")
                config = CrawlerRunConfig(**fast_params)
                result = await crawler.arun(url=url, config=config)
                
                if result.success and result.markdown:
                    quality_score = evaluate_content_quality(result.markdown)
                    
                    if quality_score >= 0.6:  # 較低的品質門檻
                        self._logger.info(f"URL策略成功 {strategy_name} (品質: {quality_score:.2f})")
                        return result
                        
            except Exception as e:
                self._logger.debug(f"URL策略 {strategy_name} 失敗: {e}")
        
        # 階段3：JS 渲染最後手段（寬泛選擇器）
        self._logger.info("快速策略品質不佳，啟動 JS 渲染模式")
        js_params = get_js_params(params, original_url)
        
        try:
            config = CrawlerRunConfig(**js_params)
            result = await crawler.arun(url=original_url, config=config)
            
            if result.success and result.markdown:
                quality_score = evaluate_content_quality(result.markdown)
                self._logger.info(f"JS 渲染完成 (品質: {quality_score:.2f})")
                return result
                
        except Exception as e:
            self._logger.error(f"JS 渲染失敗: {e}")
        
        return None
    


async def main():
    """主程式進入點"""
    parser = argparse.ArgumentParser(description='Phase 10 爬蟲過濾測試')
    parser.add_argument('--sample', type=int, default=DEFAULT_SAMPLE_SIZE, 
                       help=f'隨機抽樣 URL 數量 (預設: {DEFAULT_SAMPLE_SIZE})')
    parser.add_argument('--id', type=int, 
                       help='指定單一文章 ID 進行爬取測試（與 --sample 互斥）')
    parser.add_argument('--result', type=str, default="relevant",
                       choices=["relevant", "irrelevant", "uncertain", "error"],
                       help='篩選結果類型 (預設: relevant，僅在抽樣模式中使用)')
    parser.add_argument('--concurrency', type=int, default=DEFAULT_CONCURRENCY,
                       help=f'並發 worker 數量 (預設: {DEFAULT_CONCURRENCY})')
    args = parser.parse_args()
    
    # 檢查參數互斥邏輯
    if args.id is not None and args.sample != DEFAULT_SAMPLE_SIZE:
        print("❌ 錯誤: --id 和 --sample 不能同時指定")
        print("   使用 --id 123 指定單一 ID，或使用 --sample 10 進行抽樣")
        return
    
    print("🎯 Phase 10 - Crawl4AI 過濾參數測試器")
    print("=" * 50)
    
    # 檢查環境變數
    db_path = os.getenv('DB_PATH')
    if not db_path:
        print("❌ 錯誤: 請設定 DB_PATH 環境變數")
        print("   範例: export DB_PATH=/path/to/phase8/data/index.db")
        return
    
    if not os.path.exists(db_path):
        print(f"❌ 錯誤: 資料庫檔案不存在: {db_path}")
        return
    
    print(f"📊 資料庫路徑: {db_path}")
    
    # 根據模式顯示不同資訊
    if args.id is not None:
        print(f"🎯 指定 ID 模式: 文章 ID {args.id}")
        mode_description = "指定 ID"
    else:
        print(f"🎲 抽樣模式: {args.sample} 個 URL (result={args.result})")
        mode_description = "隨機抽樣"
    
    print(f"🔧 過濾參數: {len(FILTER_PARAMS)} 個參數")
    
    # 讀取 URL
    try:
        with SQLiteReader(db_path) as reader:
            if args.id is not None:
                # 指定 ID 模式
                urls = reader.query_by_id(args.id)
                if not urls:
                    print(f"❌ 未找到 ID {args.id} 的文章記錄")
                    return
            else:
                # 抽樣模式
                urls = reader.query_sample(result=args.result, limit=args.sample)
                if not urls:
                    print(f"❌ 未找到符合條件的 URL (result={args.result})")
                    return
        
        print(f"✅ 成功載入 {len(urls)} 個 URL")
        
    except Exception as e:
        print(f"❌ 資料庫讀取失敗: {e}")
        return
    
    print("\n🚀 開始雙重爬取測試...")
    print("-" * 50)

    # 以工作者池方式執行：每位工作者重用自己的 crawler
    import crawl4ai
    total = len(urls)
    success_count = 0
    counter_lock = asyncio.Lock()

    queue: asyncio.Queue[URLRecord] = asyncio.Queue()
    for u in urls:
        queue.put_nowait(u)

    async def worker(worker_id: int):
        nonlocal success_count
        tester = CrawlTester()
        async with crawl4ai.AsyncWebCrawler(
            headless=CRAWLER_HEADLESS,
            verbose=CRAWLER_VERBOSE,
            page_timeout=PAGE_TIMEOUT
        ) as crawler:
            tester.set_crawler(crawler)
            while not queue.empty():
                try:
                    url_record = queue.get_nowait()
                except asyncio.QueueEmpty:
                    break

                print(f"\n[W{worker_id}] ID: {url_record.id}")
                print(f"         標題: {url_record.title[:TITLE_DETAIL_LENGTH]}...")
                print(f"         URL: {url_record.url}")

                raw_result, filtered_result = await tester.crawl_url(url_record)

                async with counter_lock:
                    if raw_result.success or filtered_result.success:
                        success_count += 1
                queue.task_done()

    workers = [asyncio.create_task(worker(i+1)) for i in range(max(1, args.concurrency))]
    await asyncio.gather(*workers)
    
    # 總結報告
    print("\n" + "=" * 50)
    print("✨ 測試完成！")
    print(f"📊 成功處理: {success_count}/{len(urls)} 個 URL")
    print(f"📁 結果位置:")
    print(f"   - Raw 版本: {OUTPUT_RAW_DIR}/")
    print(f"   - Filtered 版本: {OUTPUT_FILTERED_DIR}/")
    print("\n🔍 下一步:")
    print(f"1. 手動對比 {OUTPUT_RAW_DIR}/ 和 {OUTPUT_FILTERED_DIR}/ 中的檔案")
    print("2. 根據效果調整 filter_config.py 中的參數")
    print("3. 重新運行測試直到滿意")
    print("\n💡 對比指令範例:")
    print(f"   diff {OUTPUT_RAW_DIR}/123_example.md {OUTPUT_FILTERED_DIR}/123_example.md")
    print(f"   ls -la {OUTPUT_RAW_DIR}/ {OUTPUT_FILTERED_DIR}/")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️  使用者中止程式")
    except Exception as e:
        print(f"\n💥 程式異常: {e}")
        import traceback
        traceback.print_exc()
