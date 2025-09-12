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

# 動態內容處理配置
DELAY_BEFORE_RETURN_HTML = float(os.getenv('DELAY_BEFORE_RETURN_HTML', '2.0'))
PAGE_TIMEOUT = int(os.getenv('PAGE_TIMEOUT', '60000'))
SCAN_FULL_PAGE = os.getenv('SCAN_FULL_PAGE', 'false').lower() == 'true'
WAIT_FOR_IMAGES = os.getenv('WAIT_FOR_IMAGES', 'false').lower() == 'true'

# 載入本地模組
from models import URLRecord, CrawlResult
from sqlite_reader import SQLiteReader
from filter_config import FILTER_PARAMS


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
        
    async def crawl_url(self, url_record: URLRecord) -> tuple[CrawlResult, CrawlResult]:
        """
        對單一 URL 執行雙重爬取
        
        Returns:
            (raw_result, filtered_result) 元組
        """
        try:
            # 動態載入 crawl4ai
            import crawl4ai
            
            async with crawl4ai.AsyncWebCrawler(
                headless=CRAWLER_HEADLESS,
                verbose=CRAWLER_VERBOSE,
                page_timeout=PAGE_TIMEOUT
            ) as crawler:
                # Raw 爬取
                raw_result = await self._crawl_and_save(
                    crawler, url_record, "raw", {}
                )
                
                # Filtered 爬取 - 合併環境變數配置
                filtered_params = FILTER_PARAMS.copy()
                
                # 添加動態內容處理配置
                filtered_params.update({
                    'delay_before_return_html': DELAY_BEFORE_RETURN_HTML,
                    'scan_full_page': SCAN_FULL_PAGE,
                    'wait_for_images': WAIT_FOR_IMAGES
                })
                
                filtered_result = await self._crawl_and_save(
                    crawler, url_record, "filtered", filtered_params
                )
                
                return raw_result, filtered_result
                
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
                file_path = self._get_file_path(url_record, content_type)
                
                # 添加檔案頭部資訊
                content = self._add_file_header(url_record, content_type, result.markdown)
                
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
    
    def _get_file_path(self, url_record: URLRecord, content_type: str) -> str:
        """產生檔案路徑"""
        safe_title = self._safe_filename(url_record.title)
        filename = f"{url_record.id}_{safe_title}.md"
        output_dir = OUTPUT_RAW_DIR if content_type == "raw" else OUTPUT_FILTERED_DIR
        return f"{output_dir}/{filename}"
    
    def _safe_filename(self, title: str) -> str:
        """產生安全的檔案名稱"""
        # 移除特殊字元，保留中英文字母、數字、空白、連字號
        safe = re.sub(r'[^\w\s\-\u4e00-\u9fff]', '', title)
        # 將空白轉換為連字號
        safe = re.sub(r'[\s\-]+', '-', safe)
        # 限制長度並去除前後連字號
        return safe[:FILENAME_MAX_LENGTH].strip('-') or 'untitled'
    
    def _add_file_header(self, url_record: URLRecord, content_type: str, markdown_content: str) -> str:
        """添加檔案頭部資訊"""
        header = f"""<!-- Phase 10 爬取結果 -->
<!-- URL: {url_record.url} -->
<!-- Type: {content_type} -->
<!-- Timestamp: {datetime.now().isoformat()} -->
<!-- Article ID: {url_record.id} -->
<!-- Title: {url_record.title} -->
<!-- Published: {url_record.published} -->
<!-- Result: {url_record.result} -->
<!-- Confidence: {url_record.confidence} -->

---

"""
        return header + markdown_content
    
    async def _adaptive_raw_crawl(self, crawler, original_url: str):
        """自適應 Raw 爬取：嘗試多種策略，選擇最佳結果"""
        strategies = self._get_url_strategies(original_url)
        
        for strategy_name, url in strategies:
            try:
                self._logger.debug(f"嘗試策略 {strategy_name}: {url}")
                result = await crawler.arun(url=url)
                
                if result.success and result.markdown:
                    quality_score = self._evaluate_content_quality(result.markdown)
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
        fast_params = self._get_fast_params(params)
        selector_groups = self._get_selector_priority_groups()
        
        for group_name, selectors in selector_groups:
            try:
                self._logger.debug(f"測試選擇器組 {group_name}: {selectors}")
                
                # 複製參數並設置當前選擇器
                test_params = fast_params.copy()
                test_params['target_elements'] = selectors
                
                config = CrawlerRunConfig(**test_params)
                result = await crawler.arun(url=original_url, config=config)
                
                if result.success and result.markdown:
                    quality_score = self._evaluate_content_quality(result.markdown)
                    self._logger.debug(f"選擇器組 {group_name} 品質: {quality_score:.2f}")
                    
                    if quality_score >= 0.7:  # V1 品質門檻
                        self._logger.info(f"選擇器成功 {group_name} (品質: {quality_score:.2f})")
                        return result
                        
            except Exception as e:
                self._logger.debug(f"選擇器組 {group_name} 失敗: {e}")
        
        # 階段2：URL 策略備用（品質門檻降低）
        self._logger.debug("選擇器策略品質不佳，嘗試 URL 策略")
        strategies = self._get_url_strategies(original_url)
        
        for strategy_name, url in strategies:
            try:
                self._logger.debug(f"URL策略 {strategy_name}")
                config = CrawlerRunConfig(**fast_params)
                result = await crawler.arun(url=url, config=config)
                
                if result.success and result.markdown:
                    quality_score = self._evaluate_content_quality(result.markdown)
                    
                    if quality_score >= 0.6:  # 較低的品質門檻
                        self._logger.info(f"URL策略成功 {strategy_name} (品質: {quality_score:.2f})")
                        return result
                        
            except Exception as e:
                self._logger.debug(f"URL策略 {strategy_name} 失敗: {e}")
        
        # 階段3：JS 渲染最後手段（寬泛選擇器）
        self._logger.info("快速策略品質不佳，啟動 JS 渲染模式")
        js_params = self._get_js_params(params, original_url)
        
        try:
            config = CrawlerRunConfig(**js_params)
            result = await crawler.arun(url=original_url, config=config)
            
            if result.success and result.markdown:
                quality_score = self._evaluate_content_quality(result.markdown)
                self._logger.info(f"JS 渲染完成 (品質: {quality_score:.2f})")
                return result
                
        except Exception as e:
            self._logger.error(f"JS 渲染失敗: {e}")
        
        return None
    
    def _get_url_strategies(self, original_url: str) -> list:
        """獲取 URL 策略列表，按優先級排序"""
        strategies = [("original", original_url)]
        
        # HackerNoon 特殊處理
        if "hackernoon.com" in original_url:
            base_url = original_url.split('?')[0]
            lite_url = base_url.replace("hackernoon.com/", "hackernoon.com/lite/")
            strategies.insert(0, ("hackernoon_lite", lite_url))
        
        # Medium AMP 版本
        elif "medium.com" in original_url:
            amp_url = original_url.replace("medium.com/", "medium.com/@").replace("?", "/amp?")
            strategies.insert(0, ("medium_amp", amp_url))
        
        # 移除 RSS 參數的通用策略
        if "?source=rss" in original_url:
            clean_url = original_url.replace("?source=rss", "")
            strategies.insert(-1, ("no_rss", clean_url))
            
        return strategies
    
    def _get_selector_priority_groups(self):
        """V1 選擇器優先級分組：8層從具體到通用"""
        return [
            ("specific_article", ['article']),
            ("content_classes", ['.post-content', '.entry-content', '.article-content']),
            ("news_content", ['.news-content', '.detail-content', '.story-content']),
            ("content_ids", ['#main-content', '#post-content', '#article-content']),
            ("cms_patterns", ['.post-body', '.entry-body', '.article-body']),
            ("content_areas", ['.content-area', '.single-content', '.page-content']),
            ("main_element", ['main']),
            ("generic_content", ['.content'])
        ]
    
    def _evaluate_content_quality(self, markdown: str) -> float:
        """評估內容品質分數 (0-1)"""
        if not markdown or len(markdown.strip()) < 100:
            return 0.0
            
        lines = markdown.split('\n')
        
        # 基本指標
        total_chars = len(markdown)
        paragraph_count = len([line for line in lines if len(line.strip()) > 50])
        link_count = markdown.count('](')
        header_count = len([line for line in lines if line.startswith('#')])
        
        # 品質指標
        avg_line_length = total_chars / max(len(lines), 1)
        link_density = link_count / max(total_chars / 100, 1)  # 每 100 字的連結數
        content_ratio = paragraph_count / max(len(lines), 1)   # 實質內容比例
        
        # 評分邏輯
        score = 0.0
        
        # 長度分數 (0-0.3)
        if total_chars > 2000:
            score += 0.3
        elif total_chars > 1000:
            score += 0.2
        elif total_chars > 500:
            score += 0.1
            
        # 段落分數 (0-0.3)
        if paragraph_count > 5:
            score += 0.3
        elif paragraph_count > 2:
            score += 0.2
        elif paragraph_count > 0:
            score += 0.1
            
        # 連結密度分數 (0-0.2，連結太多扣分)
        if link_density < 0.05:  # 每100字少於5個連結
            score += 0.2
        elif link_density < 0.1:
            score += 0.1
            
        # 內容結構分數 (0-0.2)
        if header_count > 0 and content_ratio > 0.3:
            score += 0.2
        elif content_ratio > 0.2:
            score += 0.1
            
        return min(score, 1.0)
    
    def _get_fast_params(self, base_params: dict) -> dict:
        """獲取快速爬取參數（無 JS）"""
        fast_params = base_params.copy()
        
        # 移除所有 JS 相關參數
        fast_params.pop('js_code', None)
        fast_params.pop('wait_for', None)
        fast_params.pop('remove_overlay_elements', None)
        
        return fast_params
    
    def _get_js_params(self, base_params: dict, url: str) -> dict:
        """根據 URL 動態生成 JS 參數"""
        js_params = base_params.copy()
        
        # 根據網站類型調整參數
        if "hackernoon.com" in url:
            # HackerNoon 需要較長等待時間
            js_params['js_code'] = [
                "window.scrollTo(0, document.body.scrollHeight * 0.5);",
                "await new Promise(resolve => setTimeout(resolve, 3000));"
            ]
            js_params['wait_for'] = 'js:() => document.querySelectorAll("p").length > 5'
            
        elif "medium.com" in url:
            # Medium 通常載入較快
            js_params['js_code'] = [
                "window.scrollTo(0, document.body.scrollHeight * 0.3);",
                "await new Promise(resolve => setTimeout(resolve, 1500));"
            ]
            js_params['wait_for'] = 'js:() => document.querySelector("article") !== null'
            
        else:
            # 通用網站使用中等參數
            js_params['js_code'] = [
                "window.scrollTo(0, document.body.scrollHeight * 0.4);", 
                "await new Promise(resolve => setTimeout(resolve, 2000));"
            ]
            js_params['wait_for'] = 'js:() => document.querySelectorAll("p").length > 3'
            
        return js_params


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
    
    # 執行雙重爬取
    tester = CrawlTester()
    success_count = 0
    
    for i, url_record in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] ID: {url_record.id}")
        print(f"         標題: {url_record.title[:TITLE_DETAIL_LENGTH]}...")
        print(f"         URL: {url_record.url}")
        
        raw_result, filtered_result = await tester.crawl_url(url_record)
        
        if raw_result.success or filtered_result.success:
            success_count += 1
    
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