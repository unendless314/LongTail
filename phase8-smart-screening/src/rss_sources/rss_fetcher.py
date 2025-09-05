"""
RSS 抓取和儲存模組

負責從 RSS 源抓取內容並儲存到資料庫和檔案系統
"""

import hashlib
import sqlite3
import time
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
import xml.etree.ElementTree as ET
import re

from utils.db import connect_db
from utils.config_loader import get_config

logger = logging.getLogger(__name__)

class RSSFetcher:
    """RSS 內容抓取器"""
    
    def __init__(self, db_path: str = None, content_root: str = None):
        # 載入配置
        try:
            config = get_config()
            storage_config = config.get_storage_config()
            rss_config = config.get_rss_config()
        except Exception as e:
            logger.error(f"配置載入失敗: {e}")
            raise
        
        # 使用配置或預設路徑
        self.db_path = Path(db_path or storage_config['database_path'])
        self.content_root = Path(content_root or storage_config['content_base_path'])
        
        if not self.db_path.exists():
            raise FileNotFoundError(f"資料庫不存在: {self.db_path}")
        
        # 確保內容目錄存在
        self.content_root.mkdir(parents=True, exist_ok=True)
        
        # 從配置載入請求參數
        self.request_timeout = rss_config['request_timeout']
        self.request_delay = rss_config['request_delay']
        self.max_retries = rss_config['max_retries']
        self.backoff_base = rss_config['backoff_base']
        self.user_agent = rss_config['user_agent']
        self.progress_interval = rss_config['progress_interval']
        self.title_max_length = rss_config['title_max_length']
        self.lead_max_length = rss_config['lead_max_length']
        
        logger.info(f"RSS Fetcher 已初始化，配置: timeout={self.request_timeout}s, delay={self.request_delay}s, retries={self.max_retries}")
        
    def fetch_from_source(self, source_id: int) -> Dict[str, int]:
        """
        從指定源抓取 RSS 內容
        
        Args:
            source_id: RSS 源 ID
            
        Returns:
            Dict: 抓取統計 {'new_articles': count, 'updated_articles': count, 'errors': count}
        """
        logger.info(f"開始抓取源 {source_id}")
        
        # 獲取源資訊
        source_info = self._get_source_info(source_id)
        if not source_info:
            logger.error(f"源 {source_id} 不存在")
            return {'new_articles': 0, 'updated_articles': 0, 'errors': 1}
        
        if not source_info['active']:
            logger.warning(f"源 {source_id} 已停用，跳過抓取")
            return {'new_articles': 0, 'updated_articles': 0, 'errors': 0}
        
        try:
            # 抓取 RSS 內容
            rss_content = self._fetch_rss_content(source_info['xml_url'])
            if not rss_content:
                self._update_source_error(source_id, "RSS 內容抓取失敗")
                return {'new_articles': 0, 'updated_articles': 0, 'errors': 1}
            
            # 解析 RSS
            articles = self._parse_rss_content(rss_content, source_info)
            if not articles:
                self._update_source_error(source_id, "RSS 解析失敗")
                return {'new_articles': 0, 'updated_articles': 0, 'errors': 1}
            
            # 儲存文章
            stats = self._save_articles(articles, source_id)
            
            # 更新源成功狀態
            self._update_source_success(source_id)
            
            logger.info(f"源 {source_id} 抓取完成: {stats}")
            return stats
            
        except Exception as e:
            logger.error(f"源 {source_id} 抓取失敗: {e}")
            self._update_source_error(source_id, str(e))
            return {'new_articles': 0, 'updated_articles': 0, 'errors': 1}
        finally:
            # 請求間隔
            time.sleep(self.request_delay)
    
    def fetch_from_multiple_sources(self, source_ids: List[int], 
                                  max_errors: int = None) -> Dict[str, int]:
        """
        從多個源抓取內容
        
        Args:
            source_ids: RSS 源 ID 清單
            max_errors: 最大容許錯誤數（None 則使用配置預設值）
            
        Returns:
            Dict: 總計抓取統計
        """
        # 使用配置的預設 max_errors
        if max_errors is None:
            try:
                config = get_config()
                max_errors = config.get_rss_config()['max_errors']
            except ConfigError:
                max_errors = 10  # 最後的預設值
        
        logger.info(f"開始批次抓取 {len(source_ids)} 個源，最大錯誤數: {max_errors}")
        
        total_stats = {'new_articles': 0, 'updated_articles': 0, 'errors': 0}
        error_count = 0
        
        for i, source_id in enumerate(source_ids, 1):
            logger.info(f"處理源 {source_id} ({i}/{len(source_ids)})")
            
            stats = self.fetch_from_source(source_id)
            
            # 累積統計
            for key in total_stats:
                total_stats[key] += stats[key]
            
            # 檢查錯誤數量
            if stats['errors'] > 0:
                error_count += 1
                if error_count >= max_errors:
                    logger.warning(f"錯誤數量達到上限 ({max_errors})，停止抓取")
                    break
            
            # 進度報告（使用配置的間隔）
            if i % self.progress_interval == 0:
                logger.info(f"已處理 {i}/{len(source_ids)} 個源，新文章: {total_stats['new_articles']}")
        
        logger.info(f"批次抓取完成: {total_stats}")
        return total_stats
    
    def fetch_all_active_sources(self) -> Dict[str, int]:
        """抓取所有啟用的源"""
        with connect_db(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT id FROM sources 
                WHERE active = TRUE AND id > 0
                ORDER BY last_success ASC NULLS FIRST
            """)
            source_ids = [row[0] for row in cursor.fetchall()]
        
        if not source_ids:
            logger.warning("沒有找到啟用的 RSS 源")
            return {'new_articles': 0, 'updated_articles': 0, 'errors': 0}
        
        return self.fetch_from_multiple_sources(source_ids)
    
    def _get_source_info(self, source_id: int) -> Optional[Dict]:
        """獲取源資訊"""
        with connect_db(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT * FROM sources WHERE id = ?
            """, (source_id,))
            
            result = cursor.fetchone()
            return dict(result) if result else None
    
    def _fetch_rss_content(self, url: str) -> Optional[str]:
        """抓取 RSS URL 內容"""
        import urllib.request
        import urllib.error
        import gzip
        import io
        import re
        
        for attempt in range(self.max_retries):
            try:
                # 設定 User-Agent（使用配置）
                req = urllib.request.Request(url)
                req.add_header('User-Agent', self.user_agent)
                req.add_header('Accept', 'application/rss+xml, application/xml, text/xml, */*;q=0.2')
                req.add_header('Accept-Encoding', 'gzip, deflate')
                # Add browser-like headers to improve acceptance
                try:
                    parsed = urlparse(url)
                    referer = f"{parsed.scheme}://{parsed.netloc}/"
                    req.add_header('Referer', referer)
                except Exception:
                    pass
                req.add_header('Accept-Language', 'en-US,en;q=0.9')
                
                with urllib.request.urlopen(req, timeout=self.request_timeout) as response:
                    raw = response.read()
                    # 解壓縮
                    encoding = response.headers.get('Content-Encoding', '').lower()
                    if 'gzip' in encoding:
                        try:
                            raw = gzip.decompress(raw)
                        except OSError:
                            # 某些伺服器會錯誤標示 gzip；忽略解壓錯誤
                            pass
                    
                    # 嘗試從 Content-Type 取 charset
                    content_type = response.headers.get('Content-Type', '')
                    charset = None
                    if 'charset=' in content_type:
                        charset = content_type.split('charset=')[-1].split(';')[0].strip()
                    
                    # 從 XML 宣告推測 encoding
                    if not charset:
                        head = raw[:200].decode('ascii', errors='ignore')
                        m = re.search(r"encoding=['\"]([A-Za-z0-9_-]+)['\"]", head)
                        if m:
                            charset = m.group(1)
                    
                    # 解碼
                    for enc in filter(None, [charset, 'utf-8', 'utf-16', 'latin-1']):
                        try:
                            text = raw.decode(enc, errors='replace')
                            break
                        except Exception:
                            continue
                    else:
                        # 最後退路
                        try:
                            text = raw.decode('utf-8', errors='ignore')
                        except Exception:
                            text = ''
                    
                    # 移除 BOM
                    text = text.lstrip('\ufeff')
                    return text
                    
            except urllib.error.HTTPError as e:
                logger.warning(f"HTTP錯誤 {e.code} 抓取 {url} (嘗試 {attempt + 1}/{self.max_retries})")
                if e.code in [404, 403, 410]:  # 永久錯誤
                    break
                    
            except urllib.error.URLError as e:
                logger.warning(f"URL錯誤抓取 {url} (嘗試 {attempt + 1}/{self.max_retries}): {e}")
                
            except Exception as e:
                logger.warning(f"抓取錯誤 {url} (嘗試 {attempt + 1}/{self.max_retries}): {e}")
            
            if attempt < self.max_retries - 1:
                time.sleep(self.backoff_base ** attempt)  # 指數退避（使用配置）
        
        return None
    
    def _parse_rss_content(self, content: str, source_info: Dict) -> List[Dict]:
        """解析 RSS 內容"""
        articles = []
        
        try:
            # 清理 XML 內容
            content = content.strip()
            if not content:
                return articles
            
            # 快速檢查是否是 HTML 錯頁
            if content[:256].lower().lstrip().startswith("<!doctype html") or content[:64].lower().lstrip().startswith("<html"):
                src = source_info.get('xml_url') if isinstance(source_info, dict) else ''
                logger.error(f"收到非XML內容(HTML)，可能是網站防護或錯誤頁面 | source={src}")
                return []

            # 解析 XML
            root = ET.fromstring(content)
            
            # 處理不同的 RSS 格式
            if root.tag in ['rss', 'RSS']:
                articles = self._parse_rss_format(root, source_info)
            elif root.tag.endswith('feed'):  # Atom
                articles = self._parse_atom_format(root, source_info)
            else:
                logger.warning(f"未知的 RSS 格式: {root.tag}")
                
        except ET.ParseError as e:
            logger.error(f"RSS XML 解析錯誤: {e}")
            # 嘗試輸出錯誤附近內容
            try:
                line, col = getattr(e, 'position', (1, 0))
                lines = content.splitlines(True)
                # 估算字元索引
                idx = sum(len(x) for x in lines[:max(0, line-1)]) + col
                start = max(0, idx - 120)
                end = min(len(content), idx + 120)
                snippet = content[start:end]
                logger.debug(f"錯誤附近片段[{start}:{end}]: {snippet!r}")
            except Exception:
                logger.debug(f"RSS內容前200字元: {content[:200]!r}")

            # 嘗試常見修復後再解析一次
            try:
                sanitized = self._sanitize_xml_common(content)
                root = ET.fromstring(sanitized)
                # 若修復成功，繼續以修復後內容解析
                if root.tag in ['rss', 'RSS']:
                    return self._parse_rss_format(root, source_info)
                elif root.tag.endswith('feed'):
                    return self._parse_atom_format(root, source_info)
            except Exception:
                pass
        except Exception as e:
            logger.error(f"RSS 內容解析錯誤: {e}")
        
        return articles

    def _sanitize_xml_common(self, text: str) -> str:
        """修復常見 XML 問題：
        - 移除非法控制字元 (XML 1.0 禁止)
        - 將未轉義的 & 轉為 &amp;
        """
        # 移除非法控制字元（保留 \t, \n, \r）
        text = re.sub(r"[\x00-\x08\x0B\x0C\x0E-\x1F]", "", text)
        # 修正未轉義的 &（避免已正確的實體）
        text = re.sub(r"&(?!#\d+;|#x[0-9A-Fa-f]+;|[A-Za-z][A-Za-z0-9]*;)", "&amp;", text)
        return text
    
    def _parse_rss_format(self, root: ET.Element, source_info: Dict) -> List[Dict]:
        """解析標準 RSS 格式"""
        articles = []
        
        # 找到所有 item 元素
        items = root.findall('.//item')
        
        for item in items:
            article = self._extract_article_from_rss_item(item, source_info)
            if article:
                articles.append(article)
        
        return articles
    
    def _parse_atom_format(self, root: ET.Element, source_info: Dict) -> List[Dict]:
        """解析 Atom 格式"""
        articles = []
        
        # Atom 命名空間
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        
        # 找到所有 entry 元素
        entries = root.findall('atom:entry', ns) or root.findall('entry')
        
        for entry in entries:
            article = self._extract_article_from_atom_entry(entry, source_info, ns)
            if article:
                articles.append(article)
        
        return articles
    
    def _extract_article_from_rss_item(self, item: ET.Element, source_info: Dict) -> Optional[Dict]:
        """從 RSS item 提取文章資訊"""
        try:
            # 基本資訊
            title = self._get_element_text(item, 'title', '').strip()
            url = self._get_element_text(item, 'link', '').strip()
            description = self._get_element_text(item, 'description', '').strip()
            
            # 發布時間
            pub_date = self._get_element_text(item, 'pubDate', '')
            published = self._parse_datetime(pub_date)
            
            # 內容 (嘗試多個可能的元素)
            content = (
                self._get_element_text(item, 'content:encoded', '') or
                self._get_element_text(item, 'content', '') or
                description
            )
            
            # 驗證必要欄位
            if not title or not url:
                return None
            
            return {
                'title': title[:self.title_max_length],  # 使用配置的長度限制
                'url': url,
                'lead': description[:self.lead_max_length] if description else None,
                'published': published,
                'content': content,
                'source_info': source_info
            }
            
        except Exception as e:
            logger.warning(f"提取 RSS item 失敗: {e}")
            return None
    
    def _extract_article_from_atom_entry(self, entry: ET.Element, 
                                       source_info: Dict, ns: Dict) -> Optional[Dict]:
        """從 Atom entry 提取文章資訊"""
        try:
            # 基本資訊
            title = self._get_element_text(entry, 'title', '', ns)
            
            # 連結處理
            link_elem = entry.find('link', ns) or entry.find('link')
            url = ''
            if link_elem is not None:
                url = link_elem.get('href', '') or link_elem.text or ''
            
            # 摘要
            summary = self._get_element_text(entry, 'summary', '', ns)
            
            # 發布時間
            published_text = (
                self._get_element_text(entry, 'published', '', ns) or
                self._get_element_text(entry, 'updated', '', ns)
            )
            published = self._parse_datetime(published_text)
            
            # 內容
            content = (
                self._get_element_text(entry, 'content', '', ns) or
                summary
            )
            
            # 驗證必要欄位
            if not title or not url:
                return None
            
            return {
                'title': title[:self.title_max_length],  # 使用配置的長度限制
                'url': url.strip(),
                'lead': summary[:self.lead_max_length] if summary else None,
                'published': published,
                'content': content,
                'source_info': source_info
            }
            
        except Exception as e:
            logger.warning(f"提取 Atom entry 失敗: {e}")
            return None
    
    def _get_element_text(self, parent: ET.Element, tag: str, 
                         default: str = '', ns: Optional[Dict] = None) -> str:
        """安全獲取元素文字內容"""
        try:
            if ns:
                # 嘗試帶命名空間的查找
                for prefix, uri in ns.items():
                    elem = parent.find(f"{{{uri}}}{tag}")
                    if elem is not None:
                        return elem.text or default
            
            # 普通查找
            elem = parent.find(tag)
            if elem is not None:
                return elem.text or default
                
            # 嘗試沒有命名空間的查找
            for child in parent:
                if child.tag.endswith(tag):
                    return child.text or default
            
            return default
            
        except Exception:
            return default
    
    def _parse_datetime(self, date_str: str) -> Optional[datetime]:
        """解析日期時間字串"""
        if not date_str:
            return None
        
        # 常見的日期格式
        formats = [
            '%a, %d %b %Y %H:%M:%S %z',  # RFC 2822
            '%a, %d %b %Y %H:%M:%S %Z',
            '%Y-%m-%dT%H:%M:%S%z',       # ISO 8601
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d'
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str, fmt)
            except ValueError:
                continue
        
        logger.warning(f"無法解析日期: {date_str}")
        return None
    
    def _save_articles(self, articles: List[Dict], source_id: int) -> Dict[str, int]:
        """儲存文章到資料庫和檔案系統"""
        stats = {'new_articles': 0, 'updated_articles': 0, 'errors': 0}
        
        for article in articles:
            try:
                # 生成內容 hash
                content_hash = self._generate_content_hash(article)
                
                # 檢查是否已存在
                existing = self._check_article_exists(article['url'], content_hash)
                
                if existing:
                    continue  # 跳過重複文章
                
                # 儲存內容到檔案系統
                content_path = self._save_article_content(article, content_hash)
                
                # 儲存索引到資料庫
                self._save_article_index(article, source_id, content_hash, content_path)
                
                stats['new_articles'] += 1
                
            except Exception as e:
                logger.error(f"儲存文章失敗 '{article.get('title', 'Unknown')}': {e}")
                stats['errors'] += 1
        
        return stats
    
    def _generate_content_hash(self, article: Dict) -> str:
        """生成文章內容 hash"""
        content_for_hash = f"{article['title']}{article['url']}{article.get('content', '')}"
        return hashlib.sha256(content_for_hash.encode('utf-8')).hexdigest()
    
    def _check_article_exists(self, url: str, content_hash: str) -> bool:
        """檢查文章是否已存在"""
        with connect_db(self.db_path) as conn:
            cursor = conn.execute("""
                SELECT id FROM articles_index 
                WHERE url = ? OR content_hash = ?
            """, (url, content_hash))
            
            return cursor.fetchone() is not None
    
    def _save_article_content(self, article: Dict, content_hash: str) -> str:
        """儲存文章內容到檔案系統"""
        # 生成檔案路徑
        published = article.get('published') or datetime.now()
        year_month = published.strftime('%Y/%m')
        
        content_dir = self.content_root / year_month
        content_dir.mkdir(parents=True, exist_ok=True)
        
        # 檔案名
        hash_prefix = content_hash[:8]
        file_name = f"article_{hash_prefix}.txt"
        file_path = content_dir / file_name
        
        # 儲存內容
        content_text = f"""標題: {article['title']}
URL: {article['url']}
發布時間: {article.get('published', 'Unknown')}
來源: {article['source_info']['title']}
摘要: {article.get('lead', '')}

內容:
{article.get('content', '')}
"""
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content_text)
        
        # 返回相對路徑
        return str(file_path.relative_to(self.content_root.parent))
    
    def _save_article_index(self, article: Dict, source_id: int, 
                           content_hash: str, content_path: str):
        """儲存文章索引到資料庫"""
        content = article.get('content', '')
        content_size = len(content.encode('utf-8'))
        
        with connect_db(self.db_path) as conn:
            conn.execute("""
                INSERT INTO articles_index 
                (source_id, title, url, lead, published, 
                 content_file_path, content_hash, content_size)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                source_id,
                article['title'],
                article['url'],
                article.get('lead'),
                article.get('published'),
                content_path,
                content_hash,
                content_size
            ))
    
    def _update_source_success(self, source_id: int):
        """更新源成功狀態"""
        try:
            from .source_manager import SourceManager
        except ImportError:
            from source_manager import SourceManager
            
        manager = SourceManager(str(self.db_path))
        manager.update_check_status(source_id, success=True)
    
    def _update_source_error(self, source_id: int, error_msg: str):
        """更新源錯誤狀態"""
        try:
            from .source_manager import SourceManager
        except ImportError:
            from source_manager import SourceManager
            
        manager = SourceManager(str(self.db_path))
        manager.update_check_status(source_id, success=False, error_msg=error_msg)


def main():
    """測試 RSS 抓取器"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    try:
        fetcher = RSSFetcher()
        
        # 獲取前3個源進行測試
        with connect_db(fetcher.db_path) as conn:
            cursor = conn.execute("""
                SELECT id, title FROM sources 
                WHERE active = TRUE AND id > 0 
                LIMIT 3
            """)
            test_sources = cursor.fetchall()
        
        if not test_sources:
            print("❌ 沒有找到測試用的 RSS 源")
            return
        
        print(f"🧪 測試抓取 {len(test_sources)} 個源:")
        for source_id, title in test_sources:
            print(f"   • {title} (ID: {source_id})")
        
        # 執行測試抓取
        source_ids = [source[0] for source in test_sources]
        stats = fetcher.fetch_from_multiple_sources(source_ids)
        
        print(f"\n✅ 測試完成:")
        print(f"   新文章: {stats['new_articles']}")
        print(f"   更新文章: {stats['updated_articles']}")
        print(f"   錯誤: {stats['errors']}")
        
    except Exception as e:
        print(f"❌ 錯誤: {e}")

if __name__ == "__main__":
    main()
