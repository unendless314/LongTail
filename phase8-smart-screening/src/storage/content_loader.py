"""
內容載入器

負責從檔案系統載入文章內容，支援批次載入和快取
"""

import sqlite3
from utils.db import connect_db
import json
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from datetime import datetime
import logging

try:
    from .content_storage import ContentNotFoundError, ContentLoadError, ArticleNotFoundError
except ImportError:
    from content_storage import ContentNotFoundError, ContentLoadError, ArticleNotFoundError

logger = logging.getLogger(__name__)

class ContentLoader:
    """內容載入器 - 負責從檔案系統載入文章內容"""
    
    def __init__(self, content_root: str = "data/content", db_path: str = "data/index.db"):
        self.content_root = Path(content_root)
        self.db_path = Path(db_path)
        
        # 簡單的記憶體快取
        self._cache = {}
        self._cache_size_limit = 100
        
        if not self.db_path.exists():
            raise FileNotFoundError(f"資料庫不存在: {self.db_path}")
    
    def load_article_content(self, content_file_path: str, use_cache: bool = True) -> str:
        """
        從檔案系統載入文章完整內容
        
        Args:
            content_file_path: 內容檔案相對路徑
            use_cache: 是否使用快取
            
        Returns:
            str: 文章內容
        """
        # 檢查快取
        if use_cache and content_file_path in self._cache:
            logger.debug(f"從快取載入: {content_file_path}")
            return self._cache[content_file_path]
        
        full_path = self.content_root / content_file_path
        
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 提取實際內容（跳過元資料部分）
            extracted_content = self._extract_content_from_file(content)
            
            # 加入快取
            if use_cache:
                self._add_to_cache(content_file_path, extracted_content)
            
            logger.debug(f"成功載入內容: {content_file_path}")
            return extracted_content
            
        except FileNotFoundError:
            raise ContentNotFoundError(f"內容檔案不存在: {content_file_path}")
        except Exception as e:
            raise ContentLoadError(f"載入內容失敗 {content_file_path}: {e}")
    
    def load_article_by_id(self, article_id: int) -> str:
        """
        根據 article_id 載入內容
        
        Args:
            article_id: 文章 ID
            
        Returns:
            str: 文章內容
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.execute("""
                    SELECT content_file_path FROM articles_index WHERE id = ?
                """, (article_id,))
                
                result = cursor.fetchone()
                if not result:
                    raise ArticleNotFoundError(f"文章不存在: ID {article_id}")
                
                if not result['content_file_path']:
                    raise ContentNotFoundError(f"文章 {article_id} 沒有關聯的內容檔案")
                
                return self.load_article_content(result['content_file_path'])
                
        except sqlite3.Error as e:
            raise ContentLoadError(f"載入文章內容失敗: {e}")
    
    def load_articles_by_ids(self, article_ids: List[int]) -> Dict[int, str]:
        """
        批次載入多篇文章內容
        
        Args:
            article_ids: 文章 ID 清單
            
        Returns:
            Dict[int, str]: {article_id: content} 字典
        """
        results = {}
        failed_ids = []
        
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 獲取所有文章的檔案路徑
                placeholders = ','.join('?' * len(article_ids))
                cursor = conn.execute(f"""
                    SELECT id, content_file_path FROM articles_index 
                    WHERE id IN ({placeholders})
                """, article_ids)
                
                article_paths = {row['id']: row['content_file_path'] for row in cursor.fetchall()}
        
            # 批次載入內容
            for article_id in article_ids:
                try:
                    if article_id not in article_paths:
                        failed_ids.append(article_id)
                        continue
                        
                    content_path = article_paths[article_id]
                    if not content_path:
                        failed_ids.append(article_id)
                        continue
                    
                    content = self.load_article_content(content_path)
                    results[article_id] = content
                    
                except Exception as e:
                    logger.warning(f"載入文章 {article_id} 失敗: {e}")
                    failed_ids.append(article_id)
        
            if failed_ids:
                logger.warning(f"有 {len(failed_ids)} 篇文章載入失敗: {failed_ids}")
            
            logger.info(f"批次載入完成: 成功 {len(results)}, 失敗 {len(failed_ids)}")
            return results
            
        except Exception as e:
            logger.error(f"批次載入文章失敗: {e}")
            return {}
    
    def batch_load_contents(self, content_paths: List[str]) -> Dict[str, str]:
        """
        批次載入多個內容檔案
        
        Args:
            content_paths: 內容檔案路徑清單
            
        Returns:
            Dict[str, str]: {file_path: content} 字典
        """
        results = {}
        
        for path in content_paths:
            try:
                content = self.load_article_content(path)
                results[path] = content
            except Exception as e:
                logger.warning(f"載入失敗 {path}: {e}")
                results[path] = None  # 載入失敗標記
        
        successful = len([v for v in results.values() if v is not None])
        logger.info(f"批次載入路徑完成: 成功 {successful}/{len(content_paths)}")
        return results
    
    def load_articles_by_stage1_result(self, result_type: str = "relevant", 
                                     limit: Optional[int] = None) -> Dict[int, str]:
        """
        根據階段1篩選結果載入文章內容
        
        Args:
            result_type: 篩選結果類型 ('relevant', 'irrelevant', 'uncertain')
            limit: 載入數量限制
            
        Returns:
            Dict[int, str]: {article_id: content} 字典
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                query = """
                    SELECT id FROM articles_index 
                    WHERE stage1_result = ? AND content_file_path IS NOT NULL
                    ORDER BY published DESC
                """
                
                params = [result_type]
                if limit:
                    query += " LIMIT ?"
                    params.append(limit)
                
                cursor = conn.execute(query, params)
                article_ids = [row['id'] for row in cursor.fetchall()]
            
            if not article_ids:
                logger.info(f"沒有找到 stage1_result = '{result_type}' 的文章")
                return {}
            
            return self.load_articles_by_ids(article_ids)
            
        except Exception as e:
            logger.error(f"載入階段1結果文章失敗: {e}")
            return {}
    
    def load_recent_articles(self, days: int = 7, limit: int = 50) -> Dict[int, str]:
        """
        載入最近幾天的文章內容
        
        Args:
            days: 天數
            limit: 數量限制
            
        Returns:
            Dict[int, str]: {article_id: content} 字典
        """
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                cursor = conn.execute("""
                    SELECT id FROM articles_index 
                    WHERE published > datetime('now', '-{} days')
                    AND content_file_path IS NOT NULL
                    ORDER BY published DESC
                    LIMIT ?
                """.format(days), (limit,))
                
                article_ids = [row['id'] for row in cursor.fetchall()]
            
            if not article_ids:
                logger.info(f"沒有找到最近 {days} 天的文章")
                return {}
            
            return self.load_articles_by_ids(article_ids)
            
        except Exception as e:
            logger.error(f"載入最近文章失敗: {e}")
            return {}
    
    def _extract_content_from_file(self, file_content: str) -> str:
        """從檔案內容中提取實際文章內容"""
        try:
            # 尋找內容分隔線
            content_marker = "內容:\n" + "-" * 40
            
            if content_marker in file_content:
                # 分割並取得內容部分
                parts = file_content.split(content_marker, 1)
                if len(parts) > 1:
                    content_part = parts[1]
                    
                    # 移除結尾的分隔線
                    end_marker = "\n" + "=" * 80
                    if end_marker in content_part:
                        content_part = content_part.split(end_marker)[0]
                    
                    return content_part.strip()
            
            # 如果找不到標記，返回原始內容
            logger.warning("無法找到內容標記，返回原始檔案內容")
            return file_content
            
        except Exception as e:
            logger.warning(f"提取內容失敗: {e}")
            return file_content
    
    def _add_to_cache(self, key: str, content: str):
        """加入快取"""
        # 簡單的 LRU 快取實現
        if len(self._cache) >= self._cache_size_limit:
            # 移除最舊的項目
            oldest_key = next(iter(self._cache))
            del self._cache[oldest_key]
        
        self._cache[key] = content
        logger.debug(f"內容已加入快取: {key}")
    
    def clear_cache(self):
        """清除快取"""
        self._cache.clear()
        logger.info("快取已清除")
    
    def get_cache_stats(self) -> Dict:
        """獲取快取統計"""
        total_size = sum(len(content) for content in self._cache.values())
        return {
            'cache_entries': len(self._cache),
            'cache_size_limit': self._cache_size_limit,
            'total_content_size': total_size,
            'average_content_size': total_size // len(self._cache) if self._cache else 0
        }
    
    def preload_stage2_candidates(self) -> int:
        """預載入階段2候選文章到快取"""
        logger.info("開始預載入階段2候選文章")
        
        try:
            # 獲取階段2候選文章
            candidates = self.load_articles_by_stage1_result("relevant", limit=50)
            
            logger.info(f"已預載入 {len(candidates)} 篇階段2候選文章到快取")
            return len(candidates)
            
        except Exception as e:
            logger.error(f"預載入失敗: {e}")
            return 0


def main():
    """測試 ContentLoader"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    try:
        loader = ContentLoader()
        
        print("🧪 測試 ContentLoader 載入器")
        print("=" * 50)
        
        # 檢查資料庫中的文章
        with connect_db(loader.db_path) as conn:
            cursor = conn.execute("""
                SELECT id, title, content_file_path FROM articles_index 
                WHERE content_file_path IS NOT NULL 
                LIMIT 5
            """)
            test_articles = cursor.fetchall()
        
        if not test_articles:
            print("❌ 資料庫中沒有可用的測試文章")
            return
        
        print(f"📄 找到 {len(test_articles)} 篇測試文章")
        
        # 測試單篇載入
        print("\n1️⃣ 測試單篇載入")
        article_id, title, file_path = test_articles[0]
        try:
            content = loader.load_article_by_id(article_id)
            print(f"   ✅ 成功載入文章 {article_id}: {title[:50]}...")
            print(f"   • 內容長度: {len(content)} 字符")
        except Exception as e:
            print(f"   ❌ 載入失敗: {e}")
        
        # 測試批次載入
        print("\n2️⃣ 測試批次載入")
        article_ids = [article[0] for article in test_articles]
        batch_results = loader.load_articles_by_ids(article_ids)
        print(f"   • 批次載入: {len(batch_results)} / {len(article_ids)} 成功")
        
        # 測試階段1結果載入
        print("\n3️⃣ 測試階段1結果載入")
        relevant_articles = loader.load_articles_by_stage1_result("relevant", limit=3)
        print(f"   • 相關文章: {len(relevant_articles)} 篇")
        
        # 測試快取
        print("\n4️⃣ 測試快取功能")
        cache_stats = loader.get_cache_stats()
        print(f"   • 快取項目: {cache_stats['cache_entries']}")
        print(f"   • 快取大小: {cache_stats['total_content_size']} 字符")
        
        # 測試預載入
        print("\n5️⃣ 測試預載入階段2候選")
        preloaded = loader.preload_stage2_candidates()
        print(f"   • 預載入文章: {preloaded} 篇")
        
        # 顯示最終快取狀態
        final_cache_stats = loader.get_cache_stats()
        print(f"   • 最終快取項目: {final_cache_stats['cache_entries']}")
        
        print("\n✅ ContentLoader 測試完成")
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
