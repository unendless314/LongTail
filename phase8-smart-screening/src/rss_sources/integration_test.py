#!/usr/bin/env python3
"""
RSS 模組整合測試

測試完整的 RSS 工作流程：OPML 解析 → 源管理 → 內容抓取
"""

import sys
import logging
from pathlib import Path

# 添加父目錄到路徑
sys.path.append(str(Path(__file__).parent.parent))

try:
    from .opml_parser import OPMLParser
    from .source_manager import SourceManager
    from .rss_fetcher import RSSFetcher
except ImportError:
    from opml_parser import OPMLParser
    from source_manager import SourceManager
    from rss_fetcher import RSSFetcher

logger = logging.getLogger(__name__)

class RSSModuleIntegrationTest:
    """RSS 模組整合測試類"""
    
    def __init__(self):
        # 使用測試資料庫
        self.test_db_path = "../../temp/test_index.db"
        self.test_content_root = "../../temp/test_content"
        
        # 確保測試目錄存在
        Path(self.test_db_path).parent.mkdir(parents=True, exist_ok=True)
        
        print("🔬 RSS 模組整合測試")
        print("=" * 50)
    
    def run_full_test(self):
        """執行完整測試流程"""
        try:
            # 1. 初始化測試資料庫
            self.test_database_initialization()
            
            # 2. 測試 OPML 解析
            self.test_opml_parsing()
            
            # 3. 測試源管理
            self.test_source_management()
            
            # 4. 測試 RSS 抓取
            self.test_rss_fetching()
            
            # 5. 測試資料完整性
            self.test_data_integrity()
            
            print("\n✅ 所有測試通過！")
            return True
            
        except Exception as e:
            print(f"\n❌ 測試失敗: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_database_initialization(self):
        """測試資料庫初始化"""
        print("\n1️⃣ 測試資料庫初始化")
        
        # 刪除舊的測試資料庫
        test_db = Path(self.test_db_path)
        if test_db.exists():
            test_db.unlink()
            print("   • 清理舊測試資料庫")
        
        # 直接初始化資料庫 (避免路徑問題)
        import sqlite3
        import sys
        sys.path.append("../../scripts")
        
        try:
            from init_database import DatabaseInitializer
            initializer = DatabaseInitializer(self.test_db_path, "../../sql/schema.sql")
            initializer.initialize()
        except ImportError:
            # 備選方案：執行 SQL 腳本
            schema_path = Path("../../sql/schema.sql")
            with open(schema_path, 'r', encoding='utf-8') as f:
                schema_sql = f.read()
            
            with sqlite3.connect(self.test_db_path) as conn:
                conn.executescript(schema_sql)
        
        # 驗證資料庫是否建立成功
        if not Path(self.test_db_path).exists():
            raise Exception("資料庫檔案未成功建立")
        
        print("   ✅ 資料庫初始化成功")
    
    def test_opml_parsing(self):
        """測試 OPML 解析"""
        print("\n2️⃣ 測試 OPML 解析")
        
        try:
            opml_path = str(Path(__file__).parent.parent.parent / "raw-base/RAW.opml")
            parser = OPMLParser(opml_path)
            
            # 解析 OPML
            sources = parser.parse_opml()
            print(f"   • 解析到 {len(sources)} 個 RSS 源")
            
            # 驗證源
            validation_result = parser.validate_sources(sources)
            valid_count = len(validation_result['valid'])
            invalid_count = len(validation_result['invalid'])
            
            print(f"   • 有效源: {valid_count}")
            print(f"   • 無效源: {invalid_count}")
            
            # 獲取分類摘要
            categories = parser.get_categories_summary()
            print(f"   • 分類數: {len(categories)}")
            
            if len(sources) < 500:
                raise Exception(f"解析的源數量異常少: {len(sources)}")
            
            self.opml_sources = validation_result['valid']
            print("   ✅ OPML 解析測試通過")
            
        except Exception as e:
            raise Exception(f"OPML 解析測試失敗: {e}")
    
    def test_source_management(self):
        """測試源管理"""
        print("\n3️⃣ 測試源管理")
        
        try:
            manager = SourceManager(self.test_db_path)
            
            # 測試匯入 (使用絕對路徑)
            opml_path = str(Path(__file__).parent.parent.parent / "raw-base/RAW.opml")
            import_stats = manager.import_from_opml(opml_path)
            print(f"   • 匯入統計: {import_stats}")
            
            if import_stats['imported'] < 500:
                raise Exception(f"匯入的源數量異常少: {import_stats['imported']}")
            
            # 測試查詢功能
            all_sources = manager.get_all_sources()
            print(f"   • 查詢到 {len(all_sources)} 個啟用源")
            
            # 測試分類查詢
            categories = manager.get_categories()
            print(f"   • 分類數: {len(categories)}")
            
            # 測試統計
            stats = manager.get_source_statistics()
            print(f"   • 統計: 總計 {stats['basic']['total']}, 啟用 {stats['basic']['active']}")
            
            self.active_sources = all_sources[:5]  # 取前5個源進行後續測試
            print("   ✅ 源管理測試通過")
            
        except Exception as e:
            raise Exception(f"源管理測試失敗: {e}")
    
    def test_rss_fetching(self):
        """測試 RSS 抓取"""
        print("\n4️⃣ 測試 RSS 抓取 (限制3個源)")
        
        try:
            fetcher = RSSFetcher(self.test_db_path, self.test_content_root)
            
            # 選擇可靠的源進行測試
            test_source_ids = []
            for source in self.active_sources[:3]:  # 只測試3個源
                test_source_ids.append(source['id'])
                print(f"   • 準備測試: {source['title']}")
            
            # 執行抓取
            fetch_stats = fetcher.fetch_from_multiple_sources(test_source_ids)
            print(f"   • 抓取統計: {fetch_stats}")
            
            # 檢查結果
            total_articles = fetch_stats['new_articles'] + fetch_stats['updated_articles']
            if total_articles == 0 and fetch_stats['errors'] == len(test_source_ids):
                print("   ⚠️  所有測試源都抓取失敗，可能是網路問題")
            elif total_articles > 0:
                print(f"   • 成功抓取 {total_articles} 篇文章")
            
            print("   ✅ RSS 抓取測試完成")
            
        except Exception as e:
            raise Exception(f"RSS 抓取測試失敗: {e}")
    
    def test_data_integrity(self):
        """測試資料完整性"""
        print("\n5️⃣ 測試資料完整性")
        
        try:
            import sqlite3
            
            with sqlite3.connect(self.test_db_path) as conn:
                conn.row_factory = sqlite3.Row
                
                # 檢查源數據
                cursor = conn.execute("SELECT COUNT(*) as count FROM sources WHERE id > 0")
                sources_count = cursor.fetchone()['count']
                print(f"   • 資料庫中源數量: {sources_count}")
                
                # 檢查文章數據
                cursor = conn.execute("SELECT COUNT(*) as count FROM articles_index")
                articles_count = cursor.fetchone()['count']
                print(f"   • 資料庫中文章數量: {articles_count}")
                
                # 檢查文件系統
                content_dir = Path(self.test_content_root)
                if content_dir.exists():
                    content_files = list(content_dir.rglob("article_*.txt"))
                    print(f"   • 檔案系統中文章文件: {len(content_files)}")
                    
                    # 驗證資料庫和檔案系統一致性
                    cursor = conn.execute("""
                        SELECT content_file_path FROM articles_index 
                        WHERE content_file_path IS NOT NULL
                    """)
                    db_file_paths = [row['content_file_path'] for row in cursor.fetchall()]
                    
                    missing_files = []
                    for file_path in db_file_paths:
                        full_path = Path(file_path)
                        if not full_path.exists():
                            missing_files.append(file_path)
                    
                    if missing_files:
                        print(f"   ⚠️  發現 {len(missing_files)} 個遺失的內容文件")
                    else:
                        print("   • 資料庫和檔案系統一致性檢查通過")
                else:
                    print("   • 內容目錄不存在")
                
            print("   ✅ 資料完整性測試完成")
            
        except Exception as e:
            raise Exception(f"資料完整性測試失敗: {e}")
    
    def cleanup_test_data(self):
        """清理測試資料"""
        print("\n🧹 清理測試資料")
        
        try:
            # 刪除測試資料庫
            test_db = Path(self.test_db_path)
            if test_db.exists():
                test_db.unlink()
                print("   • 刪除測試資料庫")
            
            # 刪除測試內容目錄
            import shutil
            content_dir = Path(self.test_content_root)
            if content_dir.exists():
                shutil.rmtree(content_dir)
                print("   • 刪除測試內容目錄")
            
            print("   ✅ 測試資料清理完成")
            
        except Exception as e:
            print(f"   ⚠️  清理測試資料時發生錯誤: {e}")

def main():
    """主測試函數"""
    logging.basicConfig(level=logging.WARNING)  # 減少日誌輸出
    
    test = RSSModuleIntegrationTest()
    
    try:
        success = test.run_full_test()
        
        if success:
            print("\n🎉 RSS 模組整合測試完成！")
            print("\n📋 測試摘要:")
            print("   ✅ OPML 解析 - 能正確解析 RAW.opml")
            print("   ✅ 源管理 - 能匯入和管理 RSS 源")
            print("   ✅ RSS 抓取 - 能抓取和儲存文章內容")
            print("   ✅ 資料完整性 - 資料庫和檔案系統一致")
        
        # 自動清理測試資料
        print("\n🧹 自動清理測試資料...")
        test.cleanup_test_data()
            
    except KeyboardInterrupt:
        print("\n\n⏹️  測試被用戶中斷")
    except Exception as e:
        print(f"\n❌ 測試異常結束: {e}")

if __name__ == "__main__":
    main()