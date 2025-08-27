#!/usr/bin/env python3
"""
ETag條件請求工具模組
實現RSS的條件抓取機制，大幅減少無用網絡請求
"""

import logging
import sqlite3
import feedparser
import urllib.request
import urllib.error
from typing import Dict, Optional, Any
from datetime import datetime, timezone
import config
from retry_utils import RetryConfig, retry_on_failure

logger = logging.getLogger(__name__)

class ETagFetchResult:
    """ETag抓取結果封裝"""
    def __init__(self, 
                 feed_data: Optional[feedparser.FeedParserDict] = None,
                 was_modified: bool = True,
                 etag: Optional[str] = None,
                 last_modified: Optional[str] = None,
                 status_code: int = 200,
                 bytes_saved: int = 0,
                 error_details: Optional[Exception] = None):
        self.feed_data = feed_data
        self.was_modified = was_modified  # False表示304 Not Modified
        self.etag = etag
        self.last_modified = last_modified
        self.status_code = status_code
        self.bytes_saved = bytes_saved
        self.error_details = error_details  # 用於智能錯誤分類

class ETagManager:
    """ETag管理器，處理條件請求和緩存邏輯"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
    
    def get_source_etag_info(self, source_id: int) -> Dict[str, Optional[str]]:
        """獲取RSS源的ETag信息（向後相容地讀取 last_response_bytes）"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('PRAGMA foreign_keys = ON')
        cursor = conn.cursor()
        
        try:
            # 檢查欄位是否存在（測試資料庫可能沒有 last_response_bytes）
            cursor.execute("PRAGMA table_info(sources)")
            source_columns = {col[1] for col in cursor.fetchall()}

            if 'last_response_bytes' in source_columns:
                cursor.execute('''
                    SELECT etag, last_modified, fetch_status, last_response_bytes 
                    FROM sources 
                    WHERE id = ?
                ''', (source_id,))
                result = cursor.fetchone()
                if result:
                    return {
                        'etag': result[0],
                        'last_modified': result[1],
                        'fetch_status': result[2],
                        'last_response_bytes': result[3]
                    }
            else:
                cursor.execute('''
                    SELECT etag, last_modified, fetch_status 
                    FROM sources 
                    WHERE id = ?
                ''', (source_id,))
                result = cursor.fetchone()
                if result:
                    return {
                        'etag': result[0],
                        'last_modified': result[1],
                        'fetch_status': result[2],
                        'last_response_bytes': None
                    }

            # 無記錄
            return {'etag': None, 'last_modified': None, 'fetch_status': 'unknown', 'last_response_bytes': None}
                
        except sqlite3.Error as e:
            logger.error(f"查詢ETag信息失敗: {e}")
            return {'etag': None, 'last_modified': None, 'fetch_status': 'error', 'last_response_bytes': None}
        finally:
            conn.close()
    
    def update_source_etag_info(self, source_id: int, 
                               etag: Optional[str] = None,
                               last_modified: Optional[str] = None,
                               fetch_status: str = 'success',
                               bytes_saved: int = 0,
                               request_saved: bool = False,
                               last_response_bytes: Optional[int] = None):
        """更新RSS源的ETag信息（可選記錄最近一次200響應的字節數）"""
        conn = sqlite3.connect(self.db_path)
        conn.execute('PRAGMA foreign_keys = ON')
        cursor = conn.cursor()
        
        try:
            # 獲取當前統計數據
            cursor.execute('''
                SELECT bytes_saved, requests_saved 
                FROM sources 
                WHERE id = ?
            ''', (source_id,))
            
            current_stats = cursor.fetchone()
            current_bytes_saved = current_stats[0] if current_stats else 0
            current_requests_saved = current_stats[1] if current_stats else 0
            
            # 累積統計
            new_bytes_saved = (current_bytes_saved or 0) + bytes_saved
            new_requests_saved = (current_requests_saved or 0) + (1 if request_saved else 0)
            
            # 檢查欄位是否存在
            cursor.execute("PRAGMA table_info(sources)")
            source_columns = {col[1] for col in cursor.fetchall()}

            if 'last_response_bytes' in source_columns and last_response_bytes is not None:
                cursor.execute('''
                    UPDATE sources SET 
                        etag = ?,
                        last_modified = ?,
                        fetch_status = ?,
                        bytes_saved = ?,
                        requests_saved = ?,
                        last_checked = ?,
                        last_response_bytes = ?
                    WHERE id = ?
                ''', (etag, last_modified, fetch_status, new_bytes_saved, 
                      new_requests_saved, datetime.now(timezone.utc).isoformat(), int(last_response_bytes), source_id))
            else:
                cursor.execute('''
                    UPDATE sources SET 
                        etag = ?,
                        last_modified = ?,
                        fetch_status = ?,
                        bytes_saved = ?,
                        requests_saved = ?,
                        last_checked = ?
                    WHERE id = ?
                ''', (etag, last_modified, fetch_status, new_bytes_saved, 
                      new_requests_saved, datetime.now(timezone.utc).isoformat(), source_id))
            
            conn.commit()
            
            if request_saved:
                logger.info(f"💾 RSS源 {source_id}: 節省請求，累計節省 {new_requests_saved} 次請求，{new_bytes_saved/1024:.1f}KB 帶寬")
                
        except sqlite3.Error as e:
            logger.error(f"更新ETag信息失敗: {e}")
        finally:
            conn.close()

def fetch_rss_with_etag(url: str, source_id: int, 
                       retry_config: RetryConfig = None,
                       etag_manager: ETagManager = None) -> ETagFetchResult:
    """
    使用ETag條件請求抓取RSS
    
    Args:
        url: RSS URL
        source_id: 源ID（用於查詢/更新ETag信息）
        retry_config: 重試配置
        etag_manager: ETag管理器
        
    Returns:
        ETagFetchResult: 抓取結果
    """
    if etag_manager is None:
        etag_manager = ETagManager(config.DB_PATH)
    
    # 獲取已存儲的ETag信息
    etag_info = etag_manager.get_source_etag_info(source_id)
    stored_etag = etag_info.get('etag')
    stored_last_modified = etag_info.get('last_modified')
    stored_last_bytes = etag_info.get('last_response_bytes') or 0
    
    @retry_on_failure(retry_config or RetryConfig())
    def _fetch_with_conditional_request():
        """執行條件HTTP請求"""
        
        # 設置User-Agent
        user_agent = getattr(config, 'USER_AGENT', 'RSS Monitor Bot 1.0')
        
        # 準備請求
        request = urllib.request.Request(url)
        request.add_header('User-Agent', user_agent)
        
        # 添加條件請求標頭
        if stored_etag:
            request.add_header('If-None-Match', stored_etag)
            logger.debug(f"添加 If-None-Match: {stored_etag}")
            
        if stored_last_modified:
            request.add_header('If-Modified-Since', stored_last_modified)
            logger.debug(f"添加 If-Modified-Since: {stored_last_modified}")
        
        try:
            # 發送HTTP請求
            logger.debug(f"發送條件請求: {url}")
            response = urllib.request.urlopen(request, timeout=config.RSS_TIMEOUT)
            
            # 讀取響應
            content = response.read()
            # 嘗試使用Content-Length（若轉發或壓縮導致缺失，回退到實際內容長度）
            content_length_header = response.headers.get('Content-Length')
            try:
                actual_content_length = int(content_length_header) if content_length_header is not None else len(content)
            except ValueError:
                actual_content_length = len(content)
            
            # 獲取響應標頭
            headers = response.headers
            new_etag = headers.get('ETag')
            new_last_modified = headers.get('Last-Modified') 
            
            logger.debug(f"收到200響應，內容長度: {actual_content_length}字節")
            if new_etag:
                logger.debug(f"新ETag: {new_etag}")
            
            # 使用feedparser解析內容
            feed = feedparser.parse(content)
            
            # 更新ETag信息
            etag_manager.update_source_etag_info(
                source_id=source_id,
                etag=new_etag,
                last_modified=new_last_modified,
                fetch_status='success',
                last_response_bytes=actual_content_length
            )
            
            return ETagFetchResult(
                feed_data=feed,
                was_modified=True,
                etag=new_etag,
                last_modified=new_last_modified,
                status_code=200
            )
            
        except urllib.error.HTTPError as e:
            if e.code == 304:  # Not Modified
                logger.info(f"📦 RSS源未修改 (304): {url}")
                
                # 使用最近一次200 OK的實際大小作為節省帶寬；若未知，回退到50KB估算
                estimated_bytes_saved = int(stored_last_bytes) if stored_last_bytes and stored_last_bytes > 0 else 50000
                logger.debug(f"使用最近大小計算節省帶寬: {estimated_bytes_saved}字節")
                
                # 更新統計但不更新ETag（因為沒變）
                etag_manager.update_source_etag_info(
                    source_id=source_id,
                    fetch_status='not_modified',
                    bytes_saved=estimated_bytes_saved,
                    request_saved=True
                )
                
                return ETagFetchResult(
                    feed_data=None,  # 304時不返回內容
                    was_modified=False,
                    etag=stored_etag,  # 使用已存儲的ETag
                    last_modified=stored_last_modified,
                    status_code=304,
                    bytes_saved=estimated_bytes_saved,
                    error_details=None  # 304不是錯誤
                )
            else:
                # 其他HTTP錯誤，讓重試機制處理
                logger.warning(f"HTTP錯誤 {e.code}: {url}")
                raise e
                
        except Exception as e:
            logger.error(f"條件請求失敗: {url} - {e}")
            etag_manager.update_source_etag_info(
                source_id=source_id,
                fetch_status='error'
            )
            raise e
    
    try:
        return _fetch_with_conditional_request()
    except Exception as e:
        logger.error(f"ETag抓取最終失敗: {url} - {e}")
        # 返回失敗結果，包含錯誤詳情
        return ETagFetchResult(
            feed_data=None,
            was_modified=False,
            status_code=0,  # 表示網絡錯誤
            error_details=e
        )

def get_etag_statistics() -> Dict[str, Any]:
    """獲取ETag使用統計"""
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    
    try:
        # 基礎統計
        cursor.execute('SELECT COUNT(*) FROM sources')
        total_sources = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM sources WHERE etag IS NOT NULL AND etag != ""')
        etag_sources = cursor.fetchone()[0]
        
        # 狀態統計
        cursor.execute('''
            SELECT fetch_status, COUNT(*) 
            FROM sources 
            WHERE fetch_status IS NOT NULL 
            GROUP BY fetch_status
        ''')
        status_stats = dict(cursor.fetchall())
        
        # 節省統計
        cursor.execute('''
            SELECT 
                SUM(bytes_saved) as total_bytes_saved,
                SUM(requests_saved) as total_requests_saved
            FROM sources
            WHERE bytes_saved > 0 OR requests_saved > 0
        ''')
        
        savings = cursor.fetchone()
        total_bytes_saved = savings[0] or 0
        total_requests_saved = savings[1] or 0
        
        return {
            'total_sources': total_sources,
            'etag_sources': etag_sources,
            'etag_support_rate': etag_sources / total_sources if total_sources > 0 else 0,
            'status_stats': status_stats,
            'total_bytes_saved': total_bytes_saved,
            'total_requests_saved': total_requests_saved,
            'bandwidth_saved_mb': total_bytes_saved / 1024 / 1024
        }
        
    except sqlite3.Error as e:
        logger.error(f"統計查詢失敗: {e}")
        return {}
    finally:
        conn.close()

def print_etag_statistics():
    """打印ETag統計報告"""
    stats = get_etag_statistics()
    
    if not stats:
        print("❌ 無法獲取統計數據")
        return
    
    print("\n📊 ETag條件抓取統計報告")
    print("=" * 40)
    print(f"RSS源總數: {stats['total_sources']}")
    print(f"支援ETag: {stats['etag_sources']} ({stats['etag_support_rate']*100:.1f}%)")
    print()
    
    print("抓取狀態分佈:")
    for status, count in stats['status_stats'].items():
        print(f"  {status:12}: {count:4} 個源")
    print()
    
    print("節省效果:")
    print(f"  節省請求: {stats['total_requests_saved']} 次")
    print(f"  節省帶寬: {stats['bandwidth_saved_mb']:.2f} MB")
    
    if stats['total_requests_saved'] > 0:
        avg_saved_per_request = stats['total_bytes_saved'] / stats['total_requests_saved']
        print(f"  平均每次節省: {avg_saved_per_request/1024:.1f} KB")
    
    print()

# 便捷函數
def create_etag_manager() -> ETagManager:
    """創建ETag管理器實例"""
    return ETagManager(config.DB_PATH)
