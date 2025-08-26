#!/usr/bin/env python3
"""
RSS 監控系統 - 主抓取程序（修正版）
根據 MVP_SPEC.md 實現核心 RSS 抓取和關鍵字檢測功能
"""

import sqlite3
import feedparser
import time
import re
import logging
import socket
import os
from datetime import datetime, timezone
from bs4 import BeautifulSoup
from logging.handlers import RotatingFileHandler
import config
import health_utils
from retry_utils import RetryConfig, retry_rss_fetch
from etag_utils import ETagManager, fetch_rss_with_etag, print_etag_statistics
from dedup_utils import ContentDeduplicator, print_deduplication_report

# 設置全域超時
socket.setdefaulttimeout(config.RSS_TIMEOUT)

# 設置日誌
if config.ENABLE_LOGGING:
    # 確保 logs 目錄存在
    os.makedirs('logs', exist_ok=True)
    
    # 配置日誌處理器
    handlers = [
        RotatingFileHandler('logs/rss_monitor.log', maxBytes=10*1024*1024, backupCount=3),
        logging.StreamHandler()
    ]
    
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=handlers
    )
else:
    logging.basicConfig(level=logging.CRITICAL)

logger = logging.getLogger(__name__)

class RSSMonitor:
    def __init__(self):
        self.db_path = config.DB_PATH
        
        # 初始化重試配置
        if config.RETRY_ENABLED:
            self.retry_config = RetryConfig(
                max_retries=config.RETRY_MAX_ATTEMPTS,
                initial_delay=config.RETRY_INITIAL_DELAY,
                backoff_factor=config.RETRY_BACKOFF_FACTOR,
                max_delay=config.RETRY_MAX_DELAY,
                jitter=config.RETRY_JITTER
            )
            logger.info(f"🔄 重試機制已啟用: 最大重試{config.RETRY_MAX_ATTEMPTS}次")
        else:
            self.retry_config = None
            logger.info("❌ 重試機制已禁用")
        
        # 初始化ETag管理器
        if config.ETAG_ENABLED:
            self.etag_manager = ETagManager(self.db_path)
            logger.info("📦 ETag條件抓取已啟用")
        else:
            self.etag_manager = None
            logger.info("❌ ETag條件抓取已禁用")
        
        # 初始化內容去重器
        if config.DEDUP_ENABLED:
            self.deduplicator = ContentDeduplicator(self.db_path)
            logger.info("🔍 內容去重機制已啟用")
        else:
            self.deduplicator = None
            logger.info("❌ 內容去重機制已禁用")
            
        logger.info("🚀 RSS 監控系統啟動")
    
    def get_sources(self):
        """獲取所有 RSS 源"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('PRAGMA foreign_keys = ON')
        cursor = conn.cursor()
        # 嘗試過濾被禁用的源（若無該欄位則回退）
        try:
            cursor.execute('SELECT id, title, url FROM sources WHERE COALESCE(disabled, 0) = 0 ORDER BY id')
            sources = cursor.fetchall()
        except sqlite3.OperationalError:
            cursor.execute('SELECT id, title, url FROM sources ORDER BY id')
            sources = cursor.fetchall()
        conn.close()
        return sources
    
    def fetch_feed(self, url, source_id=None):
        """抓取單個 RSS 源（支援ETag條件抓取和重試機制）"""
        # 優先使用ETag條件抓取
        if config.ETAG_ENABLED and self.etag_manager and source_id:
            result = fetch_rss_with_etag(
                url=url, 
                source_id=source_id,
                retry_config=self.retry_config,
                etag_manager=self.etag_manager
            )
            
            if result.status_code == 304:
                # 304 Not Modified - 內容未變更
                return None  # 返回None表示跳過處理
            elif result.feed_data:
                return result.feed_data
            else:
                # ETag抓取失敗，回退到傳統方式
                logger.warning(f"ETag抓取失敗，回退到傳統方式: {url}")
        
        # 傳統抓取方式（帶重試機制）
        if config.RETRY_ENABLED and self.retry_config:
            return retry_rss_fetch(url, self.retry_config)
        else:
            # 原始的非重試實現
            try:
                logger.debug(f"正在抓取: {url}")
                
                # 設置 User-Agent
                feedparser.USER_AGENT = config.USER_AGENT
                
                # 抓取 RSS
                feed = feedparser.parse(url)
                
                if feed.bozo:
                    logger.warning(f"RSS 解析警告 {url}: {feed.bozo_exception}")
                
                return feed
                
            except Exception as e:
                logger.error(f"抓取失敗 {url}: {e}")
                return None
    
    def extract_project_name(self, title, content):
        """從標題和內容中提取項目名稱（優化版本）"""
        text = f"{title} {content}"
        
        candidates = []
        
        # 遍歷所有模式，收集候選項目名及其分數
        for pattern_info in config.PROJECT_NAME_PATTERNS:
            pattern = pattern_info['pattern']
            score = pattern_info['score']
            match_type = pattern_info['type']
            
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                # 清理匹配結果
                name = match.strip()
                name_upper = name.upper()
                
                # 基本驗證（傳遞match_type用於ticker例外處理）
                if not self._is_valid_project_name(name, name_upper, match_type):
                    continue
                
                # 語境驗證（降低假陽性）
                if not self._validate_context(text, name, match_type):
                    continue
                
                # 計算最終分數（結合模式分數和名稱品質分數）
                quality_score = self._calculate_name_quality_score(name, match_type)
                final_score = score + quality_score
                
                candidates.append({
                    'name': name,
                    'score': final_score,
                    'type': match_type,
                    'raw_score': score,
                    'quality_score': quality_score
                })
        
        if not candidates:
            return None
        
        # 選擇最高分候選項目
        best_candidate = max(candidates, key=lambda x: x['score'])
        
        # 只返回分數足夠高的候選項目
        if best_candidate['score'] >= 6:  # 設定最低分數閾值
            logger.debug(f"項目名提取: {best_candidate['name']} (分數:{best_candidate['score']}, 類型:{best_candidate['type']})")
            return best_candidate['name']
        
        return None
    
    def _is_valid_project_name(self, name, name_upper, match_type=None):
        """基本項目名驗證（支援ticker類型例外處理）"""
        # 長度檢查
        if len(name) < 2 or len(name) > 25:
            return False
            
        # 排除純數字
        if name.isdigit():
            return False
        
        # ticker類型例外處理：繞過排除詞檢查
        if match_type == 'ticker':
            # ticker類型只需要基本驗證
            return re.search(r'[A-Za-z]', name) is not None
            
        # 排除已知的無意義詞（非ticker類型）
        if name_upper in config.EXCLUDED_WORDS:
            return False
            
        # 排除純符號或特殊字符
        if not re.search(r'[A-Za-z]', name):
            return False
            
        # 排除看起來像URL片段的
        if any(fragment in name.lower() for fragment in ['http', 'www', '.com', '.org', '.io']):
            return False
            
        return True
    
    def _validate_context(self, text, name, match_type):
        """語境驗證，減少假陽性"""
        # 對於通用引用模式，需要更嚴格的語境檢查
        if match_type == 'generic_quote':
            # 檢查是否在句子開頭或跟隨項目相關詞彙
            quote_pattern = rf'(?:^|[.!?]\s+|introducing\s+|announcing\s+|launching\s+)"{re.escape(name)}"'
            if not re.search(quote_pattern, text, re.IGNORECASE):
                return False
        
        # 排除明顯的非項目語境
        name_context_pattern = rf'\b{re.escape(name)}\b.{{0,50}}'
        context_matches = re.findall(name_context_pattern, text, re.IGNORECASE)
        
        for context in context_matches:
            context_lower = context.lower()
            
            # 如果名稱出現在這些語境中，可能不是項目名
            negative_contexts = [
                'click here', 'read more', 'learn more', 'find out', 
                'contact us', 'follow us', 'subscribe', 'newsletter',
                'cookie', 'privacy', 'terms', 'conditions'
            ]
            
            if any(neg_ctx in context_lower for neg_ctx in negative_contexts):
                return False
        
        return True
    
    def _calculate_name_quality_score(self, name, match_type):
        """計算項目名品質分數"""
        score = 0
        
        # 長度獎勵（適中長度更可能是真實項目名）
        if 3 <= len(name) <= 15:
            score += 2
        elif len(name) <= 2:
            score -= 1
            
        # 大寫字母模式獎勵
        if re.match(r'^[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*$', name):  # 標準標題格式
            score += 2
        elif re.match(r'^[A-Z]+$', name) and 2 <= len(name) <= 6:  # 代幣符號格式
            score += 1
            
        # 特定模式的額外獎勵
        if match_type in ['branded', 'ticker', 'quoted_launch']:
            score += 1
            
        # 包含數字的輕微懲罰（除非是版本號格式）
        if re.search(r'\d', name) and not re.match(r'.*\s+v?\d+(\.\d+)*$', name):
            score -= 1
            
        return score
    
    def detect_keywords(self, title, content):
        """檢測關鍵字並返回置信度（加入單詞邊界，降低假陽性）"""
        import re
        text = f"{title} {content}"

        # 在實例上緩存已編譯的關鍵字正則，避免重複編譯
        if not hasattr(self, '_keyword_regex_cache'):
            self._keyword_regex_cache = {}

        def pattern_for_keyword(kw: str) -> re.Pattern:
            """為關鍵字生成word-boundary敏感的正則模式，單詞允許常見動詞後綴"""
            key = ('kw', kw)
            cached = self._keyword_regex_cache.get(key)
            if cached is not None:
                return cached

            parts = [p for p in kw.strip().split() if p]
            if len(parts) == 1:
                base = re.escape(parts[0])
                # 對於純字母單詞，允許常見後綴（s/es/ed/ing）保持與既有行為近似
                if parts[0].isalpha():
                    regex = rf"\b{base}(?:s|es|ed|ing)?\b"
                else:
                    regex = rf"\b{base}\b"
            else:
                # 多詞關鍵字：在詞之間使用單個或多個空白
                escaped = [rf"\b{re.escape(p)}\b" for p in parts]
                regex = r"\s+".join(escaped)

            compiled = re.compile(regex, re.IGNORECASE)
            self._keyword_regex_cache[key] = compiled
            return compiled

        matched_keywords = []
        confidence = 'low'

        # 高置信度關鍵字
        for kw in config.CURRENT_HIGH_KEYWORDS:
            if pattern_for_keyword(kw).search(text):
                matched_keywords.append(kw)
                confidence = 'high'

        # 中置信度關鍵字（僅在尚未達到high時）
        if confidence != 'high':
            for kw in config.CURRENT_MEDIUM_KEYWORDS:
                if pattern_for_keyword(kw).search(text):
                    matched_keywords.append(kw)
                    confidence = 'medium'

        # 低置信度（僅在仍為low時記錄匹配）
        if confidence == 'low':
            for kw in config.CURRENT_LOW_KEYWORDS:
                if pattern_for_keyword(kw).search(text):
                    matched_keywords.append(kw)

        return matched_keywords, confidence

    def check_negative_keywords(self, title, content, categories_text=None):
        """檢測是否命中負面關鍵字（黑名單）。
        僅在最簡版中檢查 title/clean summary/可用的 categories。
        返回命中的負面詞列表（可能為空）。
        """
        import re
        if not config.NEGATIVE_FILTER_ENABLED:
            return []

        text = f"{title or ''} {content or ''} {categories_text or ''}"

        # 緩存編譯後的負面關鍵字正則
        if not hasattr(self, '_neg_kw_regex_cache'):
            self._neg_kw_regex_cache = {}

        def pattern_for_neg_keyword(kw: str) -> re.Pattern:
            key = ('neg', kw)
            cached = self._neg_kw_regex_cache.get(key)
            if cached is not None:
                return cached

            parts = [p for p in kw.strip().split() if p]
            if len(parts) == 1:
                base = re.escape(parts[0])
                if parts[0].isalpha():
                    regex = rf"\b{base}(?:s|es|ed|ing)?\b"
                else:
                    regex = rf"\b{base}\b"
            else:
                escaped = [rf"\b{re.escape(p)}\b" for p in parts]
                regex = r"\s+".join(escaped)

            compiled = re.compile(regex, re.IGNORECASE)
            self._neg_kw_regex_cache[key] = compiled
            return compiled

        matched = []
        for kw in getattr(config, 'NEGATIVE_KEYWORDS', []):
            if pattern_for_neg_keyword(kw).search(text):
                matched.append(kw)

        return matched
    
    def save_article(self, conn, source_id, entry):
        """保存文章到數據庫（支援內容去重）"""
        # 準備文章數據
        title = entry.get('title', 'No Title')
        link = entry.get('link', '')
        summary = entry.get('summary', entry.get('description', ''))
        
        # 處理發布時間
        published = None
        if hasattr(entry, 'published_parsed') and entry.published_parsed:
            published = datetime(*entry.published_parsed[:6]).isoformat()
        elif hasattr(entry, 'updated_parsed') and entry.updated_parsed:
            published = datetime(*entry.updated_parsed[:6]).isoformat()
        
        # 使用去重器保存文章
        if config.DEDUP_ENABLED and self.deduplicator:
            # 清理內容用於去重檢查
            clean_content = self.clean_html_content(summary)
            
            success, article_id, status = self.deduplicator.save_article_with_dedup_info(
                conn=conn,
                source_id=source_id,
                title=title,
                url=link,
                content=clean_content,
                published=published,
                entry=entry
            )
            
            if not success:
                logger.debug(f"跳過文章 ({status}): {title[:50]}...")
                return False
                
            logger.debug(f"保存文章 ({status}): {title[:50]}...")
            
        else:
            # 傳統保存方式
            cursor = conn.cursor()
            
            try:
                # 插入文章
                cursor.execute('''
                    INSERT OR IGNORE INTO articles 
                    (source_id, title, url, content, published) 
                    VALUES (?, ?, ?, ?, ?)
                ''', (source_id, title, link, summary, published))
                
                if cursor.rowcount > 0:
                    article_id = cursor.lastrowid
                    logger.debug(f"新文章保存: {title[:50]}...")
                else:
                    logger.debug(f"文章已存在: {title[:50]}...")
                    return False
                    
            except sqlite3.IntegrityError:
                logger.debug(f"文章已存在: {title[:50]}...")
                return False
            except Exception as e:
                logger.error(f"保存文章失敗: {e}")
                return False
        
        # 檢測關鍵字 - 使用清理後的文字
        clean_content = self.clean_html_content(summary)
        
        # Debug 日誌：記錄 HTML 清洗效果（僅在 DEBUG 模式下）
        if logger.isEnabledFor(logging.DEBUG):
            if summary and '<' in summary and len(summary) != len(clean_content):
                logger.debug(f"HTML清洗效果 - 標題: {title[:50]}...")
                logger.debug(f"  原始長度: {len(summary)} -> 清洗後: {len(clean_content)}")
                logger.debug(f"  清洗後內容: {clean_content[:200]}...")
        
        matched_keywords, confidence = self.detect_keywords(title, clean_content)
        
        if matched_keywords:
            # 黑名單過濾（最簡實作）
            try:
                categories_text = ''
                tags = getattr(entry, 'tags', None)
                if tags:
                    try:
                        categories_text = ' '.join([
                            (t.get('term') if isinstance(t, dict) else getattr(t, 'term', '')) or ''
                            for t in tags
                        ])
                    except Exception:
                        categories_text = ''
                neg_hits = self.check_negative_keywords(title, clean_content, categories_text)
            except Exception:
                neg_hits = []

            if neg_hits:
                logger.info(f"🧹 排除噪音: 命中負面詞 {', '.join(neg_hits)} - {title[:50]}...")
                return True  # 文章已處理（已寫入/或因去重略過），僅不記錄為潛在項目

            # 提取項目名 - 也使用清理後的文字
            project_name = self.extract_project_name(title, clean_content)
            
            if config.DRY_RUN:
                logger.info(f"🧪 DRY_RUN: 發現潛在項目 [{confidence}]: {project_name or 'Unknown'} - {title[:50]}... (keywords: {', '.join(matched_keywords)})")
            else:
                # 保存潛在項目
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO potential_projects 
                    (article_id, project_name, keywords_matched, confidence) 
                    VALUES (?, ?, ?, ?)
                ''', (article_id, project_name, ', '.join(matched_keywords), confidence))
                
                logger.info(f"🎯 發現潛在項目 [{confidence}]: {project_name or 'Unknown'} - {title[:50]}...")
            
        return True
    
    def update_source_check_time(self, conn, source_id):
        """更新源的最後檢查時間"""
        if config.DRY_RUN:
            return
            
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE sources SET last_checked = ? WHERE id = ?',
            (datetime.now(timezone.utc).isoformat(), source_id)
        )
        conn.commit()
    
    def clean_html_content(self, html_content):
        """清理 HTML 標籤，保留純文字內容"""
        if not html_content:
            return html_content
            
        # 如果沒有 HTML 標籤，直接返回
        if '<' not in html_content:
            return html_content
        
        try:
            # 使用 BeautifulSoup 解析 HTML
            soup = BeautifulSoup(html_content, 'html.parser')
            
            # 移除腳本和樣式標籤
            for script in soup(["script", "style"]):
                script.decompose()
            
            # 提取純文字，使用空格分隔
            clean_text = soup.get_text(separator=' ', strip=True)
            
            # 清理多餘的空白字符
            clean_text = re.sub(r'\s+', ' ', clean_text)
            
            return clean_text.strip()
            
        except Exception as e:
            logger.warning(f"HTML 清理失敗，使用原始內容: {e}")
            return html_content
    
    def process_source(self, conn, source_id, title, url):
        """處理單個 RSS 源。返回 (new_articles:int, status:str)。"""
        logger.info(f"📡 處理源: {title}")
        
        feed = self.fetch_feed(url, source_id)
        
        if feed is None:
            # None可能表示304 Not Modified（ETag優化）或真正的錯誤
            if config.ETAG_ENABLED and self.etag_manager:
                # 檢查是否是304情況
                etag_info = self.etag_manager.get_source_etag_info(source_id)
                if etag_info.get('fetch_status') == 'not_modified':
                    logger.debug(f"📦 源未修改，跳過處理: {title}")
                    return 0, 'not_modified'  # 可視為可達/OK
            
            logger.warning(f"源無效或無法訪問: {url}")
            self.update_source_check_time(conn, source_id)
            return 0, 'error'
        
        if not hasattr(feed, 'entries'):
            logger.warning(f"源無文章: {url}")
            self.update_source_check_time(conn, source_id)
            return 0, 'no_new'
        
        new_articles = 0
        entries = feed.entries[:config.MAX_ARTICLES_PER_SOURCE]
        
        for entry in entries:
            if self.save_article(conn, source_id, entry):
                new_articles += 1
        
        self.update_source_check_time(conn, source_id)
        
        if new_articles > 0:
            logger.info(f"✅ {title}: 新增 {new_articles} 篇文章")
            return new_articles, 'success'
        else:
            logger.debug(f"ℹ️  {title}: 無新文章")
            return 0, 'no_new'
    
    def run(self):
        """運行 RSS 監控"""
        sources = self.get_sources()
        total_sources = len(sources)
        total_new_articles = 0
        processed_sources = 0
        
        logger.info(f"🎯 開始處理 {total_sources} 個 RSS 源")
        # 健康日誌表初始化 + 記錄本次運行
        try:
            health_utils.ensure_health_schema(self.db_path)
            run_id = health_utils.begin_run(total_sources, self.db_path)
        except Exception:
            run_id = None
        
        # 重用數據庫連接
        conn = sqlite3.connect(self.db_path)
        conn.execute('PRAGMA foreign_keys = ON')
        
        try:
            for source_id, title, url in sources:
                try:
                    new_articles, status = self.process_source(conn, source_id, title, url)
                    total_new_articles += new_articles
                    # 記錄單源結果
                    if run_id is not None:
                        try:
                            health_utils.record_fetch_result(run_id, source_id, status, new_articles, self.db_path)
                        except Exception:
                            pass
                    processed_sources += 1
                    
                    # 進度報告（包含ETag統計）
                    if processed_sources % 50 == 0:
                        progress = (processed_sources / total_sources) * 100
                        logger.info(f"📊 進度: {processed_sources}/{total_sources} ({progress:.1f}%) - 新文章: {total_new_articles}")
                        
                        # 每100個源輸出一次ETag統計
                        if config.ETAG_ENABLED and processed_sources % config.ETAG_STATS_INTERVAL == 0:
                            from etag_utils import get_etag_statistics
                            etag_stats = get_etag_statistics()
                            if etag_stats.get('total_requests_saved', 0) > 0:
                                logger.info(f"📦 ETag效果: 節省 {etag_stats['total_requests_saved']} 次請求，{etag_stats['bandwidth_saved_mb']:.1f}MB 帶寬")
                        
                        # 輸出去重統計
                        if config.DEDUP_ENABLED and self.deduplicator and processed_sources % config.DEDUP_LOG_INTERVAL == 0:
                            dedup_stats = self.deduplicator.get_stats()
                            if dedup_stats['total_checked'] > 0:
                                total_dupes = dedup_stats['url_duplicates'] + dedup_stats['guid_duplicates'] + dedup_stats['content_duplicates']
                                logger.info(f"🔍 去重效果: 檢查 {dedup_stats['total_checked']} 篇，跳過重複 {total_dupes} 篇，去重率 {dedup_stats['duplication_rate']*100:.1f}%")
                    
                    # 休眠避免過於頻繁請求
                    if config.SLEEP_BETWEEN_SOURCES > 0:
                        time.sleep(config.SLEEP_BETWEEN_SOURCES)
                        
                except KeyboardInterrupt:
                    logger.info("用戶中斷，正在退出...")
                    break
                except Exception as e:
                    logger.error(f"處理源時發生錯誤 {title}: {e}")
                    continue
        finally:
            # 最終統計 - 使用現有連接
            cursor = conn.cursor()
            
            cursor.execute('SELECT COUNT(*) FROM articles')
            total_articles = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM potential_projects')
            total_projects = cursor.fetchone()[0]
            
            cursor.execute('''
                SELECT confidence, COUNT(*) 
                FROM potential_projects 
                GROUP BY confidence 
                ORDER BY 
                    CASE confidence 
                        WHEN 'high' THEN 1 
                        WHEN 'medium' THEN 2 
                        WHEN 'low' THEN 3 
                    END
            ''')
            confidence_stats = cursor.fetchall()
            
            conn.close()
            
            logger.info(f"\n🏁 抓取完成！")
            logger.info(f"📈 統計結果:")
            logger.info(f"  處理源: {processed_sources}/{total_sources}")
            logger.info(f"  總文章: {total_articles}")
            logger.info(f"  新增文章: {total_new_articles}")
            logger.info(f"  潛在項目: {total_projects}")
            
            for confidence, count in confidence_stats:
                logger.info(f"  {confidence} 置信度: {count}")
            
            # 顯示ETag統計
            if config.ETAG_ENABLED and self.etag_manager:
                logger.info("\n📦 ETag優化統計:")
                print_etag_statistics()
            
            # 顯示去重統計
            if config.DEDUP_ENABLED and self.deduplicator:
                logger.info("\n🔍 內容去重統計:")
                print_deduplication_report()
                
                # 顯示本次運行的去重效果
                dedup_stats = self.deduplicator.get_stats()
                if dedup_stats['total_checked'] > 0:
                    logger.info("本次運行去重效果:")
                    logger.info(f"  檢查文章: {dedup_stats['total_checked']} 篇")
                    logger.info(f"  URL重複: {dedup_stats['url_duplicates']} 篇")
                    logger.info(f"  GUID重複: {dedup_stats['guid_duplicates']} 篇")
                    logger.info(f"  內容重複: {dedup_stats['content_duplicates']} 篇")
                    logger.info(f"  去重率: {dedup_stats['duplication_rate']*100:.1f}%")
                    logger.info(f"  新增文章: {dedup_stats['unique_articles']} 篇")
            # 完成本次運行
            if 'run_id' in locals() and run_id is not None:
                try:
                    health_utils.finish_run(run_id, self.db_path)
                except Exception:
                    pass

def main():
    """主函數"""
    if config.DRY_RUN:
        logger.info("🧪 DRY RUN 模式 - 不會寫入數據庫")
    
    monitor = RSSMonitor()
    monitor.run()

if __name__ == "__main__":
    main()
