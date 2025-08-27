#!/usr/bin/env python3
"""
內容去重工具模組
實現多層級去重機制：URL、GUID、內容雜湊
"""

import hashlib
import logging
import sqlite3
import re
from typing import Dict, Optional, Tuple, Any
from datetime import datetime
import config

logger = logging.getLogger(__name__)

class DeduplicationResult:
    """去重檢查結果"""
    def __init__(self, 
                 is_duplicate: bool = False,
                 duplicate_type: Optional[str] = None,
                 existing_article_id: Optional[int] = None,
                 content_hash: Optional[str] = None,
                 skip_reason: Optional[str] = None):
        self.is_duplicate = is_duplicate
        self.duplicate_type = duplicate_type  # 'url', 'guid', 'content_hash'
        self.existing_article_id = existing_article_id
        self.content_hash = content_hash
        self.skip_reason = skip_reason

class ContentDeduplicator:
    """內容去重器"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._stats = {
            'total_checked': 0,
            'url_duplicates': 0,
            'guid_duplicates': 0,
            'content_duplicates': 0,
            'unique_articles': 0
        }
    
    def extract_guid(self, entry: Dict) -> Optional[str]:
        """從RSS條目中提取GUID"""
        try:
            # RSS標準的guid欄位
            if hasattr(entry, 'guid') and entry.guid:
                return str(entry.guid).strip()
            
            # 有些RSS用id欄位
            if hasattr(entry, 'id') and entry.id:
                return str(entry.id).strip()
            
            # feedparser將guid存在entry字典中
            if isinstance(entry, dict):
                if 'guid' in entry and entry['guid']:
                    return str(entry['guid']).strip()
                if 'id' in entry and entry['id']:
                    return str(entry['id']).strip()
            
            return None
            
        except Exception as e:
            logger.debug(f"提取GUID時出錯: {e}")
            return None
    
    def calculate_content_hash(self, title: str, content: str) -> str:
        """計算內容雜湊值"""
        # 標準化內容用於雜湊計算
        normalized_title = self.normalize_text(title or "")
        normalized_content = self.normalize_text(content or "")
        
        # 組合標題和內容
        combined = f"{normalized_title}\n{normalized_content}"
        
        # 計算SHA-256並截取前32字符（節省存儲空間）
        return hashlib.sha256(combined.encode('utf-8')).hexdigest()[:32]
    
    def normalize_text(self, text: str) -> str:
        """標準化文字內容以進行比較"""
        if not text:
            return ""
        
        # 移除多餘的空白字符
        normalized = re.sub(r'\s+', ' ', text.strip())
        
        # 統一換行符
        normalized = normalized.replace('\r\n', '\n').replace('\r', '\n')
        
        # 移除HTML實體的影響（基礎版本）
        normalized = normalized.replace('&amp;', '&')
        normalized = normalized.replace('&lt;', '<')
        normalized = normalized.replace('&gt;', '>')
        normalized = normalized.replace('&quot;', '"')
        normalized = normalized.replace('&#39;', "'")
        
        return normalized.lower()  # 忽略大小寫
    
    def check_duplication(self, title: str, url: str, content: str, 
                         entry: Optional[Dict[str, Any]] = None) -> DeduplicationResult:
        """
        執行多層級去重檢查
        
        返回: DeduplicationResult 包含去重檢查結果
        """
        self._stats['total_checked'] += 1
        
        # 在 DRY_RUN 模式下，仍然執行去重檢查以驗證邏輯
        # 但會在日誌中標記為模擬檢查
        if config.DRY_RUN:
            logger.debug(f"🧪 DRY_RUN: 執行去重檢查: {title[:30]}...")
        
        conn = sqlite3.connect(self.db_path)
        conn.execute('PRAGMA foreign_keys = ON')
        cursor = conn.cursor()
        
        try:
            # Layer 1: URL去重檢查
            cursor.execute('SELECT id FROM articles WHERE url = ?', (url,))
            existing = cursor.fetchone()
            if existing:
                self._stats['url_duplicates'] += 1
                logger.debug(f"URL重複: {url}")
                return DeduplicationResult(
                    is_duplicate=True,
                    duplicate_type='url',
                    existing_article_id=existing[0],
                    skip_reason=f"URL已存在於文章 {existing[0]}"
                )
            
            # Layer 2: GUID去重檢查
            guid = self.extract_guid(entry) if entry else None
            if guid:
                cursor.execute('''
                    SELECT id FROM articles 
                    WHERE guid = ? AND guid IS NOT NULL AND guid != ''
                ''', (guid,))
                existing = cursor.fetchone()
                if existing:
                    self._stats['guid_duplicates'] += 1
                    logger.debug(f"GUID重複: {guid}")
                    return DeduplicationResult(
                        is_duplicate=True,
                        duplicate_type='guid',
                        existing_article_id=existing[0],
                        skip_reason=f"GUID已存在於文章 {existing[0]}"
                    )
            
            # Layer 3: 內容雜湊去重檢查
            content_hash = self.calculate_content_hash(title, content)
            
            # 先做快速長度檢查（優化性能）
            title_len = len(title) if title else 0
            content_len = len(content) if content else 0
            
            cursor.execute('''
                SELECT id, title, content FROM articles 
                WHERE content_hash = ? 
                OR (title_length = ? AND content_length = ? AND ABS(title_length - ?) <= 5)
            ''', (content_hash, title_len, content_len, title_len))
            
            similar_articles = cursor.fetchall()
            
            for existing_id, existing_title, existing_content in similar_articles:
                # 精確雜湊比較
                existing_hash = self.calculate_content_hash(existing_title, existing_content)
                if existing_hash == content_hash:
                    self._stats['content_duplicates'] += 1
                    logger.debug(f"內容雜湊重複: {content_hash}")
                    return DeduplicationResult(
                        is_duplicate=True,
                        duplicate_type='content_hash',
                        existing_article_id=existing_id,
                        content_hash=content_hash,
                        skip_reason=f"內容雜湊重複於文章 {existing_id}"
                    )
            
            # 沒有發現重複
            self._stats['unique_articles'] += 1
            return DeduplicationResult(
                is_duplicate=False,
                content_hash=content_hash
            )
            
        except sqlite3.Error as e:
            logger.error(f"去重檢查數據庫錯誤: {e}")
            # 發生錯誤時，為安全起見，允許保存（但記錄警告）
            content_hash = self.calculate_content_hash(title, content)
            return DeduplicationResult(
                is_duplicate=False,
                content_hash=content_hash,
                skip_reason=f"去重檢查失敗: {e}"
            )
        finally:
            conn.close()
    
    def save_article_with_dedup_info(self, conn: sqlite3.Connection,
                                   source_id: int, title: str, url: str, 
                                   content: str, published: str,
                                   entry: Optional[Dict[str, Any]] = None) -> Tuple[bool, Optional[int], str]:
        """
        保存文章並包含去重信息
        
        返回: (是否成功保存, 文章ID, 狀態訊息)
        """
        # 先進行去重檢查
        dedup_result = self.check_duplication(title, url, content, entry)
        
        if dedup_result.is_duplicate:
            logger.debug(f"跳過重複文章: {title[:50]}... ({dedup_result.skip_reason})")
            return False, dedup_result.existing_article_id, f"重複({dedup_result.duplicate_type})"
        
        # 檢查 DRY_RUN 模式
        if config.DRY_RUN:
            logger.info(f"🧪 DRY_RUN: 模擬保存新文章: {title[:50]}... (hash: {dedup_result.content_hash[:16]}...)")
            return True, -1, "DRY_RUN新文章"  # 返回假的文章ID (-1) 表示模擬保存
        
        # 保存新文章
        cursor = conn.cursor()
        
        try:
            # 提取GUID
            guid = self.extract_guid(entry) if entry else None
            
            # 計算長度
            title_len = len(title) if title else 0
            content_len = len(content) if content else 0
            
            # 插入文章（包含去重欄位）
            cursor.execute('''
                INSERT INTO articles 
                (source_id, title, url, content, published, guid, 
                 content_hash, title_length, content_length) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (source_id, title, url, content, published, guid,
                  dedup_result.content_hash, title_len, content_len))
            
            article_id = cursor.lastrowid
            logger.debug(f"新文章已保存: {title[:50]}... (ID: {article_id})")
            
            return True, article_id, "新文章"
            
        except sqlite3.IntegrityError as e:
            # URL約束衝突（不太可能，因為已經檢查過）
            logger.warning(f"文章保存衝突: {title[:50]}... - {e}")
            return False, None, f"保存衝突: {e}"
            
        except sqlite3.Error as e:
            logger.error(f"保存文章失敗: {e}")
            return False, None, f"保存失敗: {e}"
    
    def get_stats(self) -> Dict[str, Any]:
        """獲取去重統計信息"""
        stats = self._stats.copy()
        
        if stats['total_checked'] > 0:
            stats['duplication_rate'] = (
                (stats['url_duplicates'] + stats['guid_duplicates'] + stats['content_duplicates']) 
                / stats['total_checked']
            )
            stats['unique_rate'] = stats['unique_articles'] / stats['total_checked']
        else:
            stats['duplication_rate'] = 0.0
            stats['unique_rate'] = 0.0
        
        return stats
    
    def reset_stats(self) -> None:
        """重置統計計數器"""
        self._stats = {
            'total_checked': 0,
            'url_duplicates': 0,
            'guid_duplicates': 0,
            'content_duplicates': 0,
            'unique_articles': 0
        }

def create_deduplicator() -> ContentDeduplicator:
    """創建內容去重器實例"""
    return ContentDeduplicator(config.DB_PATH)

def get_deduplication_statistics() -> Dict[str, Any]:
    """獲取數據庫中的去重統計"""
    conn = sqlite3.connect(config.DB_PATH)
    cursor = conn.cursor()
    
    try:
        # 檢查是否有去重欄位
        cursor.execute("PRAGMA table_info(articles)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'content_hash' not in columns:
            return {'error': '數據庫尚未支援去重功能'}
        
        # 基礎統計
        cursor.execute('SELECT COUNT(*) FROM articles')
        total_articles = cursor.fetchone()[0]
        
        # GUID統計
        cursor.execute('SELECT COUNT(*) FROM articles WHERE guid IS NOT NULL AND guid != ""')
        articles_with_guid = cursor.fetchone()[0]
        
        # 內容雜湊統計
        cursor.execute('SELECT COUNT(*) FROM articles WHERE content_hash IS NOT NULL')
        articles_with_hash = cursor.fetchone()[0]
        
        # 重複內容統計
        cursor.execute('''
            SELECT COUNT(*) FROM (
                SELECT content_hash FROM articles 
                WHERE content_hash IS NOT NULL
                GROUP BY content_hash HAVING COUNT(*) > 1
            )
        ''')
        duplicate_content_groups = cursor.fetchone()[0]
        
        return {
            'total_articles': total_articles,
            'articles_with_guid': articles_with_guid,
            'articles_with_hash': articles_with_hash,
            'duplicate_content_groups': duplicate_content_groups,
            'guid_coverage': articles_with_guid / total_articles if total_articles > 0 else 0,
            'hash_coverage': articles_with_hash / total_articles if total_articles > 0 else 0
        }
        
    except sqlite3.Error as e:
        return {'error': f'統計查詢失敗: {e}'}
    finally:
        conn.close()

def print_deduplication_report() -> None:
    """打印去重統計報告"""
    stats = get_deduplication_statistics()
    
    if 'error' in stats:
        print(f"❌ {stats['error']}")
        return
    
    print("\n🔍 內容去重統計報告")
    print("=" * 40)
    print(f"文章總數: {stats['total_articles']}")
    print(f"包含GUID: {stats['articles_with_guid']} ({stats['guid_coverage']*100:.1f}%)")
    print(f"已計算雜湊: {stats['articles_with_hash']} ({stats['hash_coverage']*100:.1f}%)")
    print(f"重複內容組: {stats['duplicate_content_groups']}")
    print()

# 配置選項
DEDUP_ENABLED = getattr(config, 'DEDUP_ENABLED', True)
DEDUP_LOG_INTERVAL = getattr(config, 'DEDUP_LOG_INTERVAL', 50)  # 每處理多少篇文章輸出一次統計