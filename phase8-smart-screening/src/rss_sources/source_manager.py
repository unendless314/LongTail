"""
RSS 源管理模組

負責管理 RSS 源的 CRUD 操作，與資料庫交互
"""

import sqlite3
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from pathlib import Path

try:
    from .opml_parser import OPMLParser
except ImportError:
    from opml_parser import OPMLParser

logger = logging.getLogger(__name__)

class SourceManager:
    """RSS 源管理器"""
    
    def __init__(self, db_path: str = "../../data/index.db"):
        self.db_path = Path(db_path)
        
        if not self.db_path.exists():
            raise FileNotFoundError(f"資料庫不存在: {self.db_path}")
    
    def import_from_opml(self, opml_path: str = "raw-base/RAW.opml", 
                        update_existing: bool = False) -> Dict[str, int]:
        """
        從 OPML 檔案匯入 RSS 源到資料庫
        
        Args:
            opml_path: OPML 檔案路徑
            update_existing: 是否更新已存在的源
            
        Returns:
            Dict: 匯入統計 {'imported': count, 'updated': count, 'skipped': count, 'errors': count}
        """
        logger.info(f"開始從 OPML 匯入 RSS 源: {opml_path}")
        
        try:
            # 解析 OPML
            parser = OPMLParser("../../" + opml_path if not opml_path.startswith("/") else opml_path)
            sources = parser.parse_opml()
            validation_result = parser.validate_sources(sources)
            
            valid_sources = validation_result['valid']
            invalid_sources = validation_result['invalid']
            
            logger.info(f"OPML 解析完成: 有效源 {len(valid_sources)}, 無效源 {len(invalid_sources)}")
            
            # 匯入到資料庫
            stats = self._import_sources_to_db(valid_sources, update_existing)
            
            # 記錄無效源
            if invalid_sources:
                logger.warning(f"跳過 {len(invalid_sources)} 個無效源")
                for invalid in invalid_sources[:5]:  # 記錄前5個
                    logger.warning(f"  - {invalid['source'].get('title', 'Unknown')}: {invalid['reason']}")
            
            stats['invalid'] = len(invalid_sources)
            logger.info(f"匯入完成: {stats}")
            
            return stats
            
        except Exception as e:
            logger.error(f"OPML 匯入失敗: {e}")
            raise
    
    def _import_sources_to_db(self, sources: List[Dict], update_existing: bool) -> Dict[str, int]:
        """將源清單匯入到資料庫"""
        stats = {'imported': 0, 'updated': 0, 'skipped': 0, 'errors': 0}
        
        with sqlite3.connect(self.db_path) as conn:
            for source in sources:
                try:
                    result = self._import_single_source(conn, source, update_existing)
                    stats[result] += 1
                except Exception as e:
                    logger.error(f"匯入源失敗 '{source.get('title', 'Unknown')}': {e}")
                    stats['errors'] += 1
        
        return stats
    
    def _import_single_source(self, conn: sqlite3.Connection, source: Dict, 
                            update_existing: bool) -> str:
        """匯入單個 RSS 源"""
        xml_url = source['xml_url']
        
        # 檢查是否已存在
        cursor = conn.execute("SELECT id FROM sources WHERE xml_url = ?", (xml_url,))
        existing = cursor.fetchone()
        
        if existing:
            if update_existing:
                # 更新現有源
                conn.execute("""
                    UPDATE sources 
                    SET title = ?, html_url = ?, category = ?, description = ?
                    WHERE xml_url = ?
                """, (
                    source['title'],
                    source['html_url'],
                    source['category'],
                    source['description'],
                    xml_url
                ))
                return 'updated'
            else:
                return 'skipped'
        else:
            # 新增源
            conn.execute("""
                INSERT INTO sources (title, xml_url, html_url, category, description, active)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                source['title'],
                xml_url,
                source['html_url'],
                source['category'],
                source['description'],
                True  # 預設為啟用
            ))
            return 'imported'
    
    def get_all_sources(self, active_only: bool = True) -> List[Dict]:
        """獲取所有 RSS 源"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            if active_only:
                cursor = conn.execute("""
                    SELECT * FROM sources 
                    WHERE active = TRUE AND id > 0
                    ORDER BY category, title
                """)
            else:
                cursor = conn.execute("""
                    SELECT * FROM sources 
                    WHERE id > 0
                    ORDER BY category, title
                """)
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_sources_by_category(self, category: str, active_only: bool = True) -> List[Dict]:
        """根據分類獲取 RSS 源"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            if active_only:
                cursor = conn.execute("""
                    SELECT * FROM sources 
                    WHERE category = ? AND active = TRUE AND id > 0
                    ORDER BY title
                """, (category,))
            else:
                cursor = conn.execute("""
                    SELECT * FROM sources 
                    WHERE category = ? AND id > 0
                    ORDER BY title
                """, (category,))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_categories(self) -> List[Dict]:
        """獲取所有分類及其統計"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("""
                SELECT 
                    category,
                    COUNT(*) as total_sources,
                    SUM(CASE WHEN active = TRUE THEN 1 ELSE 0 END) as active_sources,
                    MAX(last_checked) as last_checked
                FROM sources 
                WHERE id > 0
                GROUP BY category
                ORDER BY active_sources DESC, category
            """)
            
            return [dict(row) for row in cursor.fetchall()]
    
    def update_source_status(self, source_id: int, active: bool) -> bool:
        """更新源的啟用狀態"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("""
                    UPDATE sources SET active = ? WHERE id = ?
                """, (active, source_id))
                
                if cursor.rowcount > 0:
                    logger.info(f"源 {source_id} 狀態已更新為 {'啟用' if active else '停用'}")
                    return True
                else:
                    logger.warning(f"源 {source_id} 不存在")
                    return False
                    
        except Exception as e:
            logger.error(f"更新源狀態失敗: {e}")
            return False
    
    def update_check_status(self, source_id: int, success: bool, error_msg: str = None):
        """更新源的檢查狀態"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                if success:
                    conn.execute("""
                        UPDATE sources 
                        SET last_checked = CURRENT_TIMESTAMP,
                            last_success = CURRENT_TIMESTAMP,
                            error_count = 0
                        WHERE id = ?
                    """, (source_id,))
                else:
                    conn.execute("""
                        UPDATE sources 
                        SET last_checked = CURRENT_TIMESTAMP,
                            error_count = error_count + 1
                        WHERE id = ?
                    """, (source_id,))
                    
                    # 如果錯誤次數過多，自動停用
                    cursor = conn.execute("SELECT error_count FROM sources WHERE id = ?", (source_id,))
                    result = cursor.fetchone()
                    if result and result[0] >= 10:  # 連續10次錯誤
                        conn.execute("UPDATE sources SET active = FALSE WHERE id = ?", (source_id,))
                        logger.warning(f"源 {source_id} 因連續錯誤過多已自動停用")
                        
        except Exception as e:
            logger.error(f"更新檢查狀態失敗: {e}")
    
    def get_source_statistics(self) -> Dict:
        """獲取源統計資訊"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # 基本統計
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total,
                    SUM(CASE WHEN active = TRUE THEN 1 ELSE 0 END) as active,
                    SUM(CASE WHEN active = FALSE THEN 1 ELSE 0 END) as inactive,
                    SUM(CASE WHEN error_count > 0 THEN 1 ELSE 0 END) as with_errors,
                    SUM(CASE WHEN last_success IS NOT NULL THEN 1 ELSE 0 END) as ever_successful
                FROM sources WHERE id > 0
            """)
            basic_stats = dict(cursor.fetchone())
            
            # 分類統計
            cursor = conn.execute("""
                SELECT category, COUNT(*) as count
                FROM sources 
                WHERE id > 0 AND active = TRUE
                GROUP BY category
                ORDER BY count DESC
            """)
            category_stats = {row['category']: row['count'] for row in cursor.fetchall()}
            
            # 最近活動統計
            cursor = conn.execute("""
                SELECT 
                    SUM(CASE WHEN last_checked > datetime('now', '-1 day') THEN 1 ELSE 0 END) as checked_last_24h,
                    SUM(CASE WHEN last_checked > datetime('now', '-7 days') THEN 1 ELSE 0 END) as checked_last_week,
                    SUM(CASE WHEN last_success > datetime('now', '-7 days') THEN 1 ELSE 0 END) as successful_last_week
                FROM sources WHERE id > 0 AND active = TRUE
            """)
            activity_stats = dict(cursor.fetchone())
            
            return {
                'basic': basic_stats,
                'categories': category_stats,
                'recent_activity': activity_stats
            }
    
    def cleanup_inactive_sources(self, days_inactive: int = 30) -> int:
        """清理長期無效的源"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                # 找到長期無效的源 (超過指定天數未成功 + 錯誤次數 >= 5)
                cursor = conn.execute("""
                    SELECT id, title FROM sources 
                    WHERE id > 0 
                    AND active = TRUE 
                    AND error_count >= 5
                    AND (
                        last_success IS NULL 
                        OR last_success < datetime('now', '-{} days')
                    )
                """.format(days_inactive))
                
                inactive_sources = cursor.fetchall()
                
                if not inactive_sources:
                    logger.info("沒有發現需要清理的無效源")
                    return 0
                
                # 停用這些源
                source_ids = [source[0] for source in inactive_sources]
                placeholders = ','.join('?' * len(source_ids))
                
                cursor = conn.execute(f"""
                    UPDATE sources 
                    SET active = FALSE 
                    WHERE id IN ({placeholders})
                """, source_ids)
                
                cleaned_count = cursor.rowcount
                logger.info(f"已清理 {cleaned_count} 個長期無效的源")
                
                # 記錄清理的源
                for source_id, title in inactive_sources:
                    logger.info(f"  - 停用源: {title} (ID: {source_id})")
                
                return cleaned_count
                
        except Exception as e:
            logger.error(f"清理無效源失敗: {e}")
            return 0
    
    def export_active_sources_opml(self, output_path: str = "temp/active_sources.opml") -> str:
        """匯出活躍源為 OPML 格式"""
        sources = self.get_all_sources(active_only=True)
        categories = {}
        
        # 按分類組織源
        for source in sources:
            category = source['category']
            if category not in categories:
                categories[category] = []
            categories[category].append(source)
        
        # 生成 OPML XML
        import xml.etree.ElementTree as ET
        
        opml = ET.Element("opml", version="2.0")
        
        # 頭部
        head = ET.SubElement(opml, "head")
        ET.SubElement(head, "title").text = "Phase 8 Active RSS Sources"
        ET.SubElement(head, "dateCreated").text = datetime.now().isoformat()
        
        # 主體
        body = ET.SubElement(opml, "body")
        
        for category_name, category_sources in categories.items():
            category_outline = ET.SubElement(body, "outline", 
                                           text=category_name, 
                                           title=category_name)
            
            for source in category_sources:
                source_attrs = {
                    'text': source['title'],
                    'title': source['title'],
                    'type': 'rss',
                    'xmlUrl': source['xml_url']
                }
                
                if source['html_url']:
                    source_attrs['htmlUrl'] = source['html_url']
                    
                if source['description']:
                    source_attrs['description'] = source['description']
                
                ET.SubElement(category_outline, "outline", **source_attrs)
        
        # 儲存檔案
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        tree = ET.ElementTree(opml)
        tree.write(output_file, encoding='utf-8', xml_declaration=True)
        
        logger.info(f"已匯出 {len(sources)} 個活躍源到: {output_file}")
        return str(output_file)


def main():
    """測試 RSS 源管理器"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    try:
        manager = SourceManager()
        
        # 顯示當前統計
        stats = manager.get_source_statistics()
        print("📊 當前源統計:")
        print(f"   總計: {stats['basic']['total']}")
        print(f"   啟用: {stats['basic']['active']}")
        print(f"   停用: {stats['basic']['inactive']}")
        print(f"   有錯誤: {stats['basic']['with_errors']}")
        
        # 如果沒有源，從 OPML 匯入
        if stats['basic']['total'] == 0:
            print("\n📥 資料庫中沒有源，從 OPML 匯入...")
            import_stats = manager.import_from_opml()
            print(f"   匯入: {import_stats['imported']}")
            print(f"   更新: {import_stats['updated']}")
            print(f"   跳過: {import_stats['skipped']}")
            print(f"   錯誤: {import_stats['errors']}")
        
        # 顯示分類
        categories = manager.get_categories()
        print(f"\n📁 分類 ({len(categories)} 個):")
        for category in categories[:5]:  # 顯示前5個
            print(f"   {category['category']}: {category['active_sources']} 個啟用源")
        
        # 匯出 OPML
        opml_file = manager.export_active_sources_opml()
        print(f"\n💾 已匯出活躍源到: {opml_file}")
        
    except Exception as e:
        print(f"❌ 錯誤: {e}")

if __name__ == "__main__":
    main()