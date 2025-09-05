"""
雙重儲存管理器

實現我們設計的雙重儲存策略：
- 主要策略：SQLite 資料庫儲存 (stage2_results 表)
- 備案策略：JSON 檔案系統儲存
- 同步機制：雙寫確保一致性
"""

import sqlite3
from utils.db import connect_db
import json
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

try:
    from .content_storage import ContentStorage, StorageError
    from .content_loader import ContentLoader
except ImportError:
    from content_storage import ContentStorage, StorageError
    from content_loader import ContentLoader

logger = logging.getLogger(__name__)

class DualStorageManager:
    """雙重儲存管理器 - 資料庫+檔案雙重儲存策略"""
    
    def __init__(self, db_path: str = "data/index.db", 
                 backup_dir: str = "data/results/projects"):
        self.db_path = Path(db_path)
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        if not self.db_path.exists():
            raise FileNotFoundError(f"資料庫不存在: {self.db_path}")
            
        # 初始化其他組件
        self.content_storage = ContentStorage(str(self.db_path), "data/content")
        self.content_loader = ContentLoader("data/content", str(self.db_path))
    
    def save_stage2_result(self, result: Dict) -> bool:
        """
        雙重儲存：優先資料庫，檔案作備案
        
        Args:
            result: 階段2分析結果
            
        Returns:
            bool: 主要儲存 (資料庫) 是否成功
        """
        article_id = result['article_id']
        logger.info(f"保存階段2結果: article_id={article_id}")
        
        try:
            # 1. 主要策略：儲存到資料庫
            db_success = self._save_to_database(result)
            
            # 2. 備案策略：儲存到檔案（總是執行）
            file_path = self._save_to_file(result)
            
            # 3. 更新 articles_index 的處理狀態
            self._update_article_status(article_id, db_success, file_path)
            
            if db_success:
                logger.info(f"階段2結果已儲存: article_id={article_id}")
            else:
                logger.warning(f"資料庫儲存失敗，但檔案備案成功: article_id={article_id}")
            
            return db_success
            
        except Exception as e:
            logger.error(f"雙重儲存失敗 (article {article_id}): {e}")
            return False
    
    def _save_to_database(self, result: Dict) -> bool:
        """儲存到 stage2_results 資料庫表"""
        try:
            with connect_db(self.db_path) as conn:
                # 檢查是否已存在
                cursor = conn.execute("""
                    SELECT id FROM stage2_results WHERE article_id = ?
                """, (result['article_id'],))
                
                existing = cursor.fetchone()
                
                if existing:
                    # 更新現有記錄
                    conn.execute("""
                        UPDATE stage2_results 
                        SET project_name = ?, token_symbol = ?, blockchain = ?, 
                            launch_type = ?, project_description = ?, launch_date = ?,
                            funding_amount = ?, official_links = ?, key_features = ?,
                            team_info = ?, partnerships = ?, token_supply = ?,
                            full_result_json = ?, extraction_confidence = ?, 
                            extraction_notes = ?, backup_file_path = ?
                        WHERE article_id = ?
                    """, self._prepare_db_values(result))
                    logger.debug(f"更新現有階段2記錄: article_id={result['article_id']}")
                else:
                    # 插入新記錄
                    conn.execute("""
                        INSERT INTO stage2_results 
                        (article_id, project_name, token_symbol, blockchain, 
                         launch_type, project_description, launch_date, funding_amount,
                         official_links, key_features, team_info, partnerships, token_supply,
                         full_result_json, extraction_confidence, extraction_notes, backup_file_path)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, self._prepare_db_values(result, is_insert=True))
                    logger.debug(f"插入新階段2記錄: article_id={result['article_id']}")
                    
            return True
            
        except sqlite3.Error as e:
            logger.error(f"資料庫儲存失敗: {e}")
            return False
    
    def _prepare_db_values(self, result: Dict, is_insert: bool = False) -> tuple:
        """準備資料庫插入/更新的數值"""
        values = [
            result.get('project_name'),
            result.get('token_symbol'),
            result.get('blockchain'),
            result.get('launch_type'),
            result.get('project_description'),
            result.get('launch_date'),
            result.get('funding_amount'),
            json.dumps(result.get('official_links', {})) if result.get('official_links') else None,
            json.dumps(result.get('key_features', [])) if result.get('key_features') else None,
            result.get('team_info'),
            json.dumps(result.get('partnerships', [])) if result.get('partnerships') else None,
            result.get('token_supply'),
            json.dumps(result, default=str),  # 完整 JSON
            result.get('extraction_confidence'),
            result.get('extraction_notes'),
            result.get('backup_file_path')  # 將在 _save_to_file 中設定
        ]
        
        if is_insert:
            # 插入時需要 article_id 在開頭
            values.insert(0, result['article_id'])
        else:
            # 更新時需要 article_id 在結尾
            values.append(result['article_id'])
        
        return tuple(values)
    
    def _save_to_file(self, result: Dict) -> str:
        """備案：儲存到 JSON 檔案"""
        article_id = result['article_id']
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        file_name = f"article_{article_id}_{timestamp}.json"
        file_path = self.backup_dir / file_name
        
        try:
            # 添加備案元資料
            backup_result = result.copy()
            backup_result.update({
                'backup_created_at': datetime.now().isoformat(),
                'backup_file_name': file_name
            })
            
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(backup_result, f, ensure_ascii=False, indent=2, default=str)
                
            try:
                relative_path = str(file_path.relative_to(Path.cwd()))
            except ValueError:
                # 如果無法建立相對路徑，使用絕對路徑
                relative_path = str(file_path)
            
            logger.debug(f"檔案備案完成: {relative_path}")
            
            # 更新 result 中的 backup_file_path
            result['backup_file_path'] = relative_path
            
            return relative_path
            
        except Exception as e:
            logger.error(f"檔案備案失敗: {e}")
            return ""
    
    def _update_article_status(self, article_id: int, db_success: bool, file_path: str):
        """更新 articles_index 的階段2處理狀態"""
        try:
            with connect_db(self.db_path) as conn:
                conn.execute("""
                    UPDATE articles_index 
                    SET stage2_processed = TRUE,
                        stage2_data_path = ?,
                        stage2_processed_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (file_path, article_id))
                
        except sqlite3.Error as e:
            logger.error(f"更新文章狀態失敗: {e}")
    
    def load_stage2_results(self, limit: int = None, 
                           confidence: str = None) -> List[Dict]:
        """
        載入階段2結果，優先從資料庫載入，失敗則用檔案備案
        
        Args:
            limit: 載入數量限制
            confidence: 信心度篩選 ('high', 'medium', 'low')
            
        Returns:
            List[Dict]: 階段2結果清單
        """
        try:
            # 主要策略：從資料庫載入
            results = self._load_from_database(limit, confidence)
            logger.info(f"從資料庫載入 {len(results)} 個階段2結果")
            return results
            
        except Exception as e:
            logger.warning(f"資料庫載入失敗，使用檔案備案: {e}")
            # 備案策略：從檔案載入
            results = self._load_from_files(limit)
            logger.info(f"從檔案備案載入 {len(results)} 個階段2結果")
            return results
    
    def _load_from_database(self, limit: int = None, confidence: str = None) -> List[Dict]:
        """從資料庫載入階段2結果"""
        with connect_db(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # 構建查詢
            query = """
                SELECT r.*, a.title, a.url, a.published, s.title as source_title
                FROM stage2_results r
                JOIN articles_index a ON r.article_id = a.id
                JOIN sources s ON a.source_id = s.id
            """
            
            params = []
            where_conditions = []
            
            if confidence:
                where_conditions.append("r.extraction_confidence = ?")
                params.append(confidence)
            
            if where_conditions:
                query += " WHERE " + " AND ".join(where_conditions)
            
            query += " ORDER BY r.created_at DESC"
            
            if limit:
                query += " LIMIT ?"
                params.append(limit)
            
            cursor = conn.execute(query, params)
            results = []
            
            for row in cursor.fetchall():
                result = dict(row)
                
                # 解析 JSON 欄位
                if result['official_links']:
                    try:
                        result['official_links'] = json.loads(result['official_links'])
                    except json.JSONDecodeError:
                        result['official_links'] = {}
                
                if result['key_features']:
                    try:
                        result['key_features'] = json.loads(result['key_features'])
                    except json.JSONDecodeError:
                        result['key_features'] = []
                
                if result['partnerships']:
                    try:
                        result['partnerships'] = json.loads(result['partnerships'])
                    except json.JSONDecodeError:
                        result['partnerships'] = []
                
                results.append(result)
            
            return results
    
    def _load_from_files(self, limit: int = None) -> List[Dict]:
        """從備案檔案載入階段2結果"""
        results = []
        json_files = sorted(self.backup_dir.glob("article_*.json"), 
                          key=lambda x: x.stat().st_mtime, reverse=True)
        
        if limit:
            json_files = json_files[:limit]
        
        for file_path in json_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    result = json.load(f)
                    results.append(result)
            except Exception as e:
                logger.warning(f"載入備案檔案失敗 {file_path}: {e}")
        
        return results
    
    def export_projects_database(self, output_path: str = "data/discovered_projects.json") -> str:
        """匯出完整的項目資料庫"""
        logger.info(f"匯出項目資料庫到: {output_path}")
        
        try:
            # 載入所有項目
            projects = self.load_stage2_results()
            
            # 按信心度和完整性排序
            projects.sort(key=lambda p: (
                0 if p.get('extraction_confidence') == 'high' else 
                1 if p.get('extraction_confidence') == 'medium' else 2,
                -len([v for v in p.values() if v is not None])  # 資訊完整度
            ))
            
            # 生成統計摘要
            summary = self._generate_projects_summary(projects)
            
            database = {
                'metadata': {
                    'generated_at': datetime.now().isoformat(),
                    'total_projects': len(projects),
                    'export_path': output_path,
                    'system': 'Phase 8 Smart Screening'
                },
                'summary': summary,
                'projects': projects
            }
            
            # 確保輸出目錄存在
            output_file = Path(output_path)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(database, f, ensure_ascii=False, indent=2, default=str)
            
            logger.info(f"項目資料庫已匯出: {len(projects)} 個項目")
            return str(output_file)
            
        except Exception as e:
            logger.error(f"匯出項目資料庫失敗: {e}")
            raise StorageError(f"匯出失敗: {e}")
    
    def _generate_projects_summary(self, projects: List[Dict]) -> Dict:
        """生成項目摘要統計"""
        if not projects:
            return {}
        
        # 信心度分佈
        confidence_dist = {}
        for project in projects:
            conf = project.get('extraction_confidence', 'unknown')
            confidence_dist[conf] = confidence_dist.get(conf, 0) + 1
        
        # 啟動類型分佈
        launch_types = {}
        for project in projects:
            launch_type = project.get('launch_type', 'Unknown')
            launch_types[launch_type] = launch_types.get(launch_type, 0) + 1
        
        # 區塊鏈分佈
        blockchains = {}
        for project in projects:
            blockchain = project.get('blockchain', 'Unknown')
            blockchains[blockchain] = blockchains.get(blockchain, 0) + 1
        
        # 平均資訊完整度
        key_fields = ['project_name', 'token_symbol', 'blockchain', 'launch_type', 'project_description']
        total_completeness = 0
        for project in projects:
            filled_fields = sum(1 for field in key_fields if project.get(field))
            completeness = filled_fields / len(key_fields)
            total_completeness += completeness
        
        avg_completeness = total_completeness / len(projects) if projects else 0
        
        return {
            'confidence_distribution': confidence_dist,
            'launch_type_distribution': launch_types,
            'blockchain_distribution': blockchains,
            'average_info_completeness': round(avg_completeness, 3),
            'high_quality_projects': len([p for p in projects 
                                        if p.get('extraction_confidence') == 'high'])
        }
    
    def sync_database_from_files(self) -> int:
        """從檔案備案恢復資料庫（容災使用）"""
        logger.info("開始從檔案備案同步資料庫")
        
        recovered_count = 0
        json_files = self.backup_dir.glob("article_*.json")
        
        for file_path in json_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    result = json.load(f)
                
                article_id = result.get('article_id')
                if not article_id:
                    continue
                
                # 檢查資料庫是否已有這筆記錄
                with connect_db(self.db_path) as conn:
                    cursor = conn.execute(
                        "SELECT COUNT(*) FROM stage2_results WHERE article_id = ?", 
                        (article_id,)
                    )
                    if cursor.fetchone()[0] == 0:
                        # 資料庫沒有，從檔案恢復
                        if self._save_to_database(result):
                            recovered_count += 1
                            
            except Exception as e:
                logger.warning(f"恢復檔案失敗 {file_path}: {e}")
        
        logger.info(f"從檔案備案恢復 {recovered_count} 筆記錄到資料庫")
        return recovered_count
    
    def get_storage_statistics(self) -> Dict:
        """獲取雙重儲存統計資訊"""
        try:
            with connect_db(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 資料庫統計
                cursor = conn.execute("""
                    SELECT 
                        COUNT(*) as total_records,
                        COUNT(CASE WHEN extraction_confidence = 'high' THEN 1 END) as high_confidence,
                        COUNT(CASE WHEN extraction_confidence = 'medium' THEN 1 END) as medium_confidence,
                        COUNT(CASE WHEN extraction_confidence = 'low' THEN 1 END) as low_confidence,
                        COUNT(CASE WHEN project_name IS NOT NULL THEN 1 END) as with_project_name
                    FROM stage2_results
                """)
                db_stats = dict(cursor.fetchone())
                
                # 檔案系統統計
                backup_files = list(self.backup_dir.glob("article_*.json"))
                file_stats = {
                    'backup_files_count': len(backup_files),
                    'backup_directory_size': sum(f.stat().st_size for f in backup_files),
                    'backup_directory': str(self.backup_dir)
                }
                
                return {
                    'database': db_stats,
                    'file_system': file_stats,
                    'consistency': {
                        'db_vs_files_ratio': db_stats['total_records'] / len(backup_files) if backup_files else 0
                    }
                }
                
        except Exception as e:
            logger.error(f"獲取儲存統計失敗: {e}")
            return {'error': str(e)}


def main():
    """測試 DualStorageManager"""
    import logging
    logging.basicConfig(level=logging.INFO)
    
    try:
        manager = DualStorageManager()
        
        print("🧪 測試 DualStorageManager 雙重儲存管理器")
        print("=" * 60)
        
        # 測試儲存
        print("\n1️⃣ 測試階段2結果儲存")
        test_result = {
            'article_id': 999,
            'project_name': '測試項目 DualStorage',
            'token_symbol': 'TEST',
            'blockchain': 'Ethereum',
            'launch_type': 'IDO',
            'project_description': '用於測試雙重儲存機制的模擬項目',
            'official_links': {'website': 'https://test.example.com'},
            'key_features': ['測試功能1', '測試功能2'],
            'extraction_confidence': 'high',
            'extraction_notes': '這是測試資料'
        }
        
        success = manager.save_stage2_result(test_result)
        print(f"   {'✅' if success else '❌'} 階段2結果儲存: {success}")
        
        # 測試載入
        print("\n2️⃣ 測試階段2結果載入")
        results = manager.load_stage2_results(limit=5)
        print(f"   • 載入到 {len(results)} 個項目")
        if results:
            print(f"   • 第一個項目: {results[0].get('project_name', 'Unknown')}")
        
        # 測試統計
        print("\n3️⃣ 測試儲存統計")
        stats = manager.get_storage_statistics()
        if 'error' not in stats:
            print(f"   • 資料庫記錄: {stats['database']['total_records']}")
            print(f"   • 備案檔案: {stats['file_system']['backup_files_count']}")
            print(f"   • 高信心項目: {stats['database']['high_confidence']}")
        else:
            print(f"   ❌ 統計錯誤: {stats['error']}")
        
        # 測試匯出
        print("\n4️⃣ 測試項目資料庫匯出")
        try:
            export_path = manager.export_projects_database("temp/test_projects.json")
            print(f"   ✅ 項目資料庫已匯出: {export_path}")
        except Exception as e:
            print(f"   ❌ 匯出失敗: {e}")
        
        print("\n✅ DualStorageManager 測試完成")
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
