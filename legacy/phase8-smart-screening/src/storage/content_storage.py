"""
內容儲存管理器

實現索引儲存分離架構：SQLite 索引 + 檔案系統內容儲存
基於我們討論的雙重儲存策略設計
"""

import os
import hashlib
import sqlite3
import json
import shutil
from datetime import datetime
from typing import Dict, Optional, Tuple, List
from pathlib import Path
import logging
from utils.db import connect_db

logger = logging.getLogger(__name__)

class StorageError(Exception):
    """儲存相關錯誤基類"""
    pass

class ContentNotFoundError(StorageError):
    """內容檔案不存在"""
    pass

class ContentLoadError(StorageError):
    """內容載入失敗"""
    pass

class ArticleNotFoundError(StorageError):
    """文章記錄不存在"""
    pass

class ContentStorage:
    """內容儲存管理器 - 負責文章內容的檔案系統儲存"""
    
    def __init__(self, db_path: str = "data/index.db", content_root: str = "data/content"):
        self.db_path = Path(db_path)
        self.content_root = Path(content_root)
        self._ensure_directories()
        
        if not self.db_path.exists():
            raise FileNotFoundError(f"資料庫不存在: {self.db_path}")
    
    def _ensure_directories(self):
        """確保內容目錄結構存在"""
        self.content_root.mkdir(parents=True, exist_ok=True)
        logger.debug(f"確保目錄存在: {self.content_root}")
    
    def save_article(self, article_data: Dict) -> Tuple[int, str]:
        """
        儲存文章，返回 (article_id, content_file_path)
        
        Args:
            article_data: 包含文章資訊的字典
                - source_id: RSS 源 ID
                - title: 標題
                - url: 網址
                - content: 內容
                - lead: 摘要 (可選)
                - published: 發布時間 (可選)
                
        Returns:
            Tuple[int, str]: (文章ID, 內容檔案相對路徑)
        """
        logger.debug(f"儲存文章: {article_data.get('title', 'Unknown')[:50]}")
        
        try:
            # 1. 預處理文章資料
            processed_data = self._preprocess_article_data(article_data)
            
            # 2. 生成檔案路徑
            content_path = self._generate_file_path(processed_data)
            
            # 3. 儲存內容到檔案系統
            full_path = self.content_root / content_path
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            self._save_content_file(full_path, processed_data)
            
            # 4. 儲存索引到 SQLite
            article_id = self._save_index_record(processed_data, content_path)
            
            logger.info(f"文章已儲存: ID={article_id}, 路徑={content_path}")
            return article_id, content_path
            
        except Exception as e:
            logger.error(f"儲存文章失敗: {e}")
            raise StorageError(f"儲存文章失敗: {e}")
    
    def _preprocess_article_data(self, article_data: Dict) -> Dict:
        """預處理文章資料"""
        processed = article_data.copy()
        
        # 生成內容 hash
        content_for_hash = f"{processed['title']}{processed['url']}{processed.get('content', '')}"
        processed['content_hash'] = hashlib.sha256(content_for_hash.encode('utf-8')).hexdigest()
        
        # 計算內容大小
        content_size = len(processed.get('content', '').encode('utf-8'))
        processed['content_size'] = content_size
        
        # 確保發布時間
        if 'published' not in processed or not processed['published']:
            processed['published'] = datetime.now()
        
        # 限制欄位長度
        if len(processed['title']) > 500:
            processed['title'] = processed['title'][:497] + "..."
        
        if processed.get('lead') and len(processed['lead']) > 1000:
            processed['lead'] = processed['lead'][:997] + "..."
        
        return processed
    
    def _generate_file_path(self, article_data: Dict) -> str:
        """生成檔案相對路徑"""
        # 從發布時間提取年月
        published = article_data.get('published')
        if isinstance(published, str):
            try:
                published = datetime.fromisoformat(published.replace('Z', '+00:00'))
            except:
                published = datetime.now()
        elif not isinstance(published, datetime):
            published = datetime.now()
        
        year_month = published.strftime('%Y/%m')
        
        # 生成檔案名
        content_hash = article_data['content_hash']
        hash_prefix = content_hash[:8]
        
        # 根據內容判斷副檔名
        content = article_data.get('content', '')
        if '<html>' in content.lower() or '<!doctype' in content.lower():
            extension = 'html'
        elif content.strip().startswith('{') or content.strip().startswith('['):
            extension = 'json'
        else:
            extension = 'txt'
        
        return f"{year_month}/article_{hash_prefix}.{extension}"
    
    def _save_content_file(self, file_path: Path, article_data: Dict):
        """儲存內容到檔案"""
        try:
            # 準備檔案內容
            content_text = self._format_content_for_file(article_data)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content_text)
                
            logger.debug(f"內容檔案已儲存: {file_path}")
            
        except Exception as e:
            raise StorageError(f"儲存內容檔案失敗: {e}")
    
    def _format_content_for_file(self, article_data: Dict) -> str:
        """格式化內容供檔案儲存"""
        # 準備元資料
        metadata_lines = [
            f"標題: {article_data['title']}",
            f"URL: {article_data['url']}",
            f"發布時間: {article_data.get('published', 'Unknown')}",
            f"內容 Hash: {article_data['content_hash']}",
            f"內容大小: {article_data['content_size']} bytes"
        ]
        
        if article_data.get('lead'):
            metadata_lines.append(f"摘要: {article_data['lead']}")
        
        # 組合完整內容
        content_sections = [
            "=" * 80,
            "Phase 8 文章內容",
            "=" * 80
        ]
        
        content_sections.extend(metadata_lines)
        content_sections.extend([
            "",
            "內容:",
            "-" * 40,
            article_data.get('content', ''),
            "",
            "=" * 80
        ])
        
        return '\n'.join(content_sections)
    
    def _save_index_record(self, article_data: Dict, content_path: str) -> int:
        """儲存索引記錄，返回 article_id"""
        try:
            with connect_db(self.db_path) as conn:
                # 檢查是否已存在相同內容
                cursor = conn.execute("""
                    SELECT id FROM articles_index 
                    WHERE url = ? OR content_hash = ?
                """, (article_data['url'], article_data['content_hash']))
                
                existing = cursor.fetchone()
                if existing:
                    logger.warning(f"文章已存在: {existing[0]}")
                    return existing[0]
                
                # 插入新記錄
                cursor = conn.execute("""
                    INSERT INTO articles_index 
                    (source_id, title, url, lead, published, 
                     content_file_path, content_hash, content_size)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    article_data['source_id'],
                    article_data['title'],
                    article_data['url'],
                    article_data.get('lead'),
                    article_data.get('published'),
                    content_path,
                    article_data['content_hash'],
                    article_data['content_size']
                ))
                
                article_id = cursor.lastrowid
                logger.debug(f"索引記錄已儲存: article_id={article_id}")
                return article_id
                
        except sqlite3.Error as e:
            raise StorageError(f"儲存索引記錄失敗: {e}")
    
    def delete_article(self, article_id: int) -> bool:
        """
        刪除文章 (包含檔案和索引記錄)
        
        Args:
            article_id: 文章 ID
            
        Returns:
            bool: 是否成功刪除
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 獲取文章資訊
                cursor = conn.execute("""
                    SELECT content_file_path FROM articles_index WHERE id = ?
                """, (article_id,))
                
                result = cursor.fetchone()
                if not result:
                    logger.warning(f"文章不存在: ID {article_id}")
                    return False
                
                content_path = result['content_file_path']
                
                # 刪除檔案
                if content_path:
                    full_path = self.content_root / content_path
                    if full_path.exists():
                        full_path.unlink()
                        logger.debug(f"已刪除內容檔案: {full_path}")
                
                # 刪除索引記錄
                conn.execute("DELETE FROM articles_index WHERE id = ?", (article_id,))
                
                logger.info(f"文章已刪除: ID={article_id}")
                return True
                
        except Exception as e:
            logger.error(f"刪除文章失敗: {e}")
            return False
    
    def get_storage_stats(self) -> Dict:
        """獲取儲存統計資訊"""
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 文章數量統計
                cursor = conn.execute("SELECT COUNT(*) as count FROM articles_index")
                total_articles = cursor.fetchone()['count']
                
                # 內容大小統計
                cursor = conn.execute("""
                    SELECT 
                        COALESCE(SUM(content_size), 0) as total_size,
                        COALESCE(AVG(content_size), 0) as avg_size,
                        COALESCE(MAX(content_size), 0) as max_size
                    FROM articles_index
                """)
                size_stats = dict(cursor.fetchone())
                
                # 處理狀態統計
                cursor = conn.execute("""
                    SELECT 
                        stage1_processed,
                        COUNT(*) as count
                    FROM articles_index 
                    GROUP BY stage1_processed
                """)
                processing_stats = {
                    bool(row['stage1_processed']): row['count'] 
                    for row in cursor.fetchall()
                }
            
            # 檔案系統統計
            directory_size = self._get_directory_size(self.content_root)
            file_count = len(list(self.content_root.rglob('article_*')))
            
            return {
                'articles': {
                    'total_count': total_articles,
                    'stage1_processed': processing_stats.get(True, 0),
                    'stage1_pending': processing_stats.get(False, 0)
                },
                'content_size': {
                    'total_bytes': size_stats['total_size'],
                    'average_bytes': size_stats['avg_size'],
                    'max_bytes': size_stats['max_size']
                },
                'file_system': {
                    'directory_size_bytes': directory_size,
                    'file_count': file_count,
                    'content_root': str(self.content_root)
                }
            }
            
        except Exception as e:
            logger.error(f"獲取儲存統計失敗: {e}")
            return {'error': str(e)}
    
    def _get_directory_size(self, path: Path) -> int:
        """計算目錄總大小"""
        total = 0
        try:
            for file_path in path.rglob('*'):
                if file_path.is_file():
                    total += file_path.stat().st_size
        except Exception as e:
            logger.warning(f"計算目錄大小失敗: {e}")
        return total
    
    def cleanup_orphaned_files(self) -> int:
        """清理沒有索引記錄的孤立檔案"""
        logger.info("開始清理孤立檔案")
        
        try:
            with connect_db(self.db_path) as conn:
                # 獲取資料庫中所有的檔案路徑
                cursor = conn.execute("SELECT content_file_path FROM articles_index")
                db_paths = {row[0] for row in cursor.fetchall() if row[0]}
            
            # 掃描檔案系統
            deleted_count = 0
            for file_path in self.content_root.rglob('article_*'):
                if file_path.is_file():
                    rel_path = str(file_path.relative_to(self.content_root))
                    if rel_path not in db_paths:
                        file_path.unlink()  # 刪除孤立檔案
                        deleted_count += 1
                        logger.debug(f"刪除孤立檔案: {rel_path}")
            
            logger.info(f"清理完成，刪除 {deleted_count} 個孤立檔案")
            return deleted_count
            
        except Exception as e:
            logger.error(f"清理孤立檔案失敗: {e}")
            return 0
    
    def validate_integrity(self) -> Dict:
        """驗證儲存完整性"""
        logger.info("開始驗證儲存完整性")
        
        issues = {
            'missing_files': [],
            'corrupted_files': [],
            'orphaned_files': [],
            'hash_mismatches': []
        }
        
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT id, content_file_path, content_hash, title 
                    FROM articles_index
                """)
                
                for row in cursor.fetchall():
                    if not row['content_file_path']:
                        continue
                        
                    file_path = self.content_root / row['content_file_path']
                    
                    # 檢查檔案存在
                    if not file_path.exists():
                        issues['missing_files'].append({
                            'id': row['id'],
                            'path': row['content_file_path'],
                            'title': row['title']
                        })
                        continue
                    
                    # 檢查檔案可讀性
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            content = f.read()
                            if len(content) == 0:
                                issues['corrupted_files'].append({
                                    'id': row['id'],
                                    'path': row['content_file_path'],
                                    'title': row['title'],
                                    'issue': '檔案為空'
                                })
                    except Exception as e:
                        issues['corrupted_files'].append({
                            'id': row['id'],
                            'path': row['content_file_path'],
                            'title': row['title'],
                            'issue': f'讀取錯誤: {e}'
                        })
            
            # 檢查孤立檔案
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT content_file_path FROM articles_index")
                db_paths = {row[0] for row in cursor.fetchall() if row[0]}
            
            for file_path in self.content_root.rglob('article_*'):
                if file_path.is_file():
                    rel_path = str(file_path.relative_to(self.content_root))
                    if rel_path not in db_paths:
                        issues['orphaned_files'].append(rel_path)
            
            total_issues = sum(len(issue_list) for issue_list in issues.values())
            logger.info(f"完整性檢查完成，發現 {total_issues} 個問題")
            
            return issues
            
        except Exception as e:
            logger.error(f"驗證完整性失敗: {e}")
            return {'error': str(e)}


def main():
    """測試 ContentStorage"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    try:
        storage = ContentStorage()
        
        print("🧪 測試 ContentStorage 儲存管理器")
        print("=" * 50)
        
        # 測試儲存文章
        test_article = {
            'source_id': 1,
            'title': "測試文章 - ContentStorage 功能驗證",
            'url': "https://example.com/test-article",
            'content': "這是一篇測試文章的內容，用於驗證 ContentStorage 的功能。\n\n包含多行文字和各種字符。",
            'lead': "測試文章摘要",
            'published': datetime.now()
        }
        
        print("\n1️⃣ 測試儲存文章")
        article_id, content_path = storage.save_article(test_article)
        print(f"   ✅ 文章已儲存: ID={article_id}, 路徑={content_path}")
        
        # 測試統計資訊
        print("\n2️⃣ 測試統計資訊")
        stats = storage.get_storage_stats()
        print(f"   • 文章總數: {stats['articles']['total_count']}")
        print(f"   • 內容總大小: {stats['content_size']['total_bytes']} bytes")
        print(f"   • 檔案系統文件數: {stats['file_system']['file_count']}")
        
        # 測試完整性檢查
        print("\n3️⃣ 測試完整性檢查")
        issues = storage.validate_integrity()
        total_issues = sum(len(issue_list) for issue_list in issues.values() if isinstance(issue_list, list))
        print(f"   • 發現問題: {total_issues} 個")
        if issues.get('missing_files'):
            print(f"     - 遺失檔案: {len(issues['missing_files'])}")
        if issues.get('corrupted_files'):
            print(f"     - 損壞檔案: {len(issues['corrupted_files'])}")
        
        # 測試刪除文章
        print("\n4️⃣ 測試刪除文章")
        success = storage.delete_article(article_id)
        print(f"   {'✅' if success else '❌'} 文章刪除: {success}")
        
        print("\n✅ ContentStorage 測試完成")
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
