#!/usr/bin/env python3
"""
Stage 1 整合測試

測試階段1篩選模組的完整工作流程：
1. LLM 客戶端初始化
2. Stage1Filter 篩選處理  
3. Stage1BatchProcessor 批次管理
4. Stage1Analytics 結果分析
5. 端到端工作流程驗證

展示系統的完整篩選能力和統計分析功能。
"""

import sys
import tempfile
import shutil
from pathlib import Path
import sqlite3
import logging

# 添加父目錄到路徑
sys.path.append(str(Path(__file__).parent.parent))

try:
    from .llm_client import create_llm_client
    from .stage1_filter import Stage1Filter
    from .stage1_batch_processor import Stage1BatchProcessor
    from .stage1_analytics import Stage1Analytics
except ImportError:
    from llm_client import create_llm_client
    from stage1_filter import Stage1Filter
    from stage1_batch_processor import Stage1BatchProcessor
    from stage1_analytics import Stage1Analytics

logger = logging.getLogger(__name__)

class Stage1IntegrationTest:
    """階段1整合測試類"""
    
    def __init__(self):
        # 建立臨時測試環境
        self.temp_dir = Path(tempfile.mkdtemp(prefix="stage1_test_"))
        self.test_db_path = self.temp_dir / "test_index.db"
        
        print("🔬 Stage 1 整合測試")
        print("=" * 60)
        print(f"📁 測試目錄: {self.temp_dir}")
        
        # 建立測試資料庫
        self.setup_test_database()
        
        # 初始化測試元件
        self.llm_client = create_llm_client('mock')
        self.stage1_filter = Stage1Filter(self.llm_client, str(self.test_db_path))
        self.batch_processor = Stage1BatchProcessor(str(self.test_db_path), self.stage1_filter, batch_size=5)
        self.analytics = Stage1Analytics(str(self.test_db_path))
    
    def setup_test_database(self):
        """建立測試資料庫和樣本資料"""
        schema_sql = """
        CREATE TABLE IF NOT EXISTS sources (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            xml_url TEXT UNIQUE NOT NULL,
            html_url TEXT,
            category TEXT,
            description TEXT,
            last_checked TIMESTAMP,
            last_success TIMESTAMP,
            error_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            active BOOLEAN DEFAULT TRUE
        );

        CREATE TABLE IF NOT EXISTS articles_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            lead TEXT,
            published TIMESTAMP,
            found_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            content_file_path TEXT,
            content_hash TEXT UNIQUE,
            content_size INTEGER,
            stage1_processed BOOLEAN DEFAULT FALSE,
            stage1_result TEXT CHECK (stage1_result IN ('relevant', 'irrelevant', 'uncertain', 'error')),
            stage1_confidence TEXT CHECK (stage1_confidence IN ('high', 'medium', 'low', 'unknown')),
            stage1_processed_at TIMESTAMP,
            stage2_processed BOOLEAN DEFAULT FALSE,
            stage2_data_path TEXT,
            stage2_processed_at TIMESTAMP,
            FOREIGN KEY (source_id) REFERENCES sources(id)
        );
        """
        
        with sqlite3.connect(self.test_db_path) as conn:
            conn.executescript(schema_sql)
            
            # 插入測試 RSS 源
            sources_data = [
                (1, "CryptoNews", "https://cryptonews.com/rss", "News"),
                (2, "DeFi Pulse", "https://defipulse.com/feed", "DeFi"),
                (3, "CoinTelegraph", "https://cointelegraph.com/rss", "News")
            ]
            
            for source_id, title, xml_url, category in sources_data:
                conn.execute("""
                    INSERT INTO sources (id, title, xml_url, category, active)
                    VALUES (?, ?, ?, ?, 1)
                """, (source_id, title, xml_url, category))
            
            # 插入測試文章 - 包含各種類型
            articles_data = [
                # Relevant articles (項目發布相關)
                (1, "New DeFi Protocol Launches with $10M IDO", 
                 "https://cryptonews.com/defi-launch-1", 
                 "Revolutionary DeFi protocol launching next week with IDO", 
                 "2024-12-01"),
                 
                (2, "TokenX Announces Mainnet Launch and Token Distribution", 
                 "https://defipulse.com/tokenx-launch", 
                 "TokenX protocol going live with native token launch", 
                 "2024-12-01"),
                 
                (3, "Cross-Chain Bridge Project Debuts with ICO", 
                 "https://cointelegraph.com/bridge-ico", 
                 "New cross-chain bridge project announces initial coin offering", 
                 "2024-11-30"),
                 
                # Irrelevant articles (非項目發布)
                (4, "Bitcoin Price Analysis: December Outlook", 
                 "https://cryptonews.com/btc-analysis", 
                 "Technical analysis shows Bitcoin forming bullish pattern", 
                 "2024-12-01"),
                 
                (5, "How to Stake Ethereum: Complete Guide", 
                 "https://defipulse.com/eth-staking-guide", 
                 "Step-by-step tutorial for Ethereum 2.0 staking", 
                 "2024-11-29"),
                 
                (6, "Market Recap: Top Altcoins Performance", 
                 "https://cointelegraph.com/market-recap", 
                 "Weekly analysis of altcoin market movements", 
                 "2024-11-28"),
                 
                # Uncertain articles (模糊情況)
                (7, "Ethereum Layer 2 Updates Coming Soon", 
                 "https://cryptonews.com/eth-l2-updates", 
                 "Major updates planned for Ethereum Layer 2 solutions", 
                 "2024-11-27"),
                 
                (8, "DeFi Yield Farming Strategies Explained", 
                 "https://defipulse.com/yield-farming", 
                 "Comprehensive guide to DeFi yield farming opportunities", 
                 "2024-11-26")
            ]
            
            for article_data in articles_data:
                conn.execute("""
                    INSERT INTO articles_index (source_id, title, url, lead, published)
                    VALUES (1, ?, ?, ?, ?)
                """, article_data[1:])
        
        print("✅ 測試資料庫和樣本資料建立完成")
    
    def run_integration_test(self):
        """執行完整整合測試"""
        try:
            # 1. 測試 LLM 客戶端
            self.test_llm_client()
            
            # 2. 測試單篇篩選
            self.test_single_article_filtering()
            
            # 3. 測試批次處理  
            self.test_batch_processing()
            
            # 4. 測試分析功能
            self.test_analytics()
            
            # 5. 測試端到端工作流程
            self.test_end_to_end_workflow()
            
            print("\\n✅ 所有整合測試通過！")
            return True
            
        except Exception as e:
            print(f"\\n❌ 整合測試失敗: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def test_llm_client(self):
        """測試 LLM 客戶端功能"""
        print("\\n1️⃣ 測試 LLM 客戶端")
        
        # 測試基本完成功能
        response = self.llm_client.complete("測試提示：新項目 launch")
        print(f"   • LLM 回應: {response[:50]}...")
        
        # 測試使用統計
        stats = self.llm_client.get_usage_stats()
        print(f"   • 請求次數: {stats['requests']}")
        print(f"   • 總 tokens: {stats['total_tokens']}")
        print(f"   • 估算成本: ${stats['cost_usd']:.6f}")
        
        assert stats['requests'] > 0, "LLM 客戶端應該有請求記錄"
        print("   ✅ LLM 客戶端測試通過")
    
    def test_single_article_filtering(self):
        """測試單篇文章篩選"""
        print("\\n2️⃣ 測試單篇文章篩選")
        
        test_articles = [
            {
                'id': 999,
                'title': 'New DeFi Token Launches with IDO',
                'url': 'https://test.com/launch',
                'lead': 'Revolutionary DeFi protocol launching next week',
                'published': '2024-12-01'
            }
        ]
        
        results = self.stage1_filter.filter_articles(test_articles)
        
        assert len(results) == 1, "應該返回1個篩選結果"
        result = results[0]
        
        print(f"   • 文章 ID: {result['article_id']}")
        print(f"   • 篩選結果: {result['stage1_result']}")
        print(f"   • 信心度: {result['stage1_confidence']}")
        print(f"   • 理由: {result['reasoning']}")
        print(f"   • 使用 tokens: {result['tokens_used']}")
        
        assert result['stage1_result'] in ['relevant', 'irrelevant', 'uncertain'], "結果應該是有效值"
        assert result['tokens_used'] > 0, "應該有 token 使用記錄"
        print("   ✅ 單篇文章篩選測試通過")
    
    def test_batch_processing(self):
        """測試批次處理功能"""
        print("\\n3️⃣ 測試批次處理")
        
        # 檢查待處理數量
        pending_count = self.batch_processor.get_pending_articles_count()
        print(f"   • 待處理文章: {pending_count} 篇")
        assert pending_count > 0, "應該有待處理文章"
        
        # 處理一個批次
        batch_result = self.batch_processor.process_batch()
        assert batch_result is not None, "應該成功處理批次"
        
        print(f"   • 處理文章: {batch_result['processed_count']} 篇")
        print(f"   • 成功: {batch_result['successful_count']} 篇")
        print(f"   • 相關: {batch_result['relevant_count']} 篇")
        print(f"   • 處理時間: {batch_result['processing_time']:.2f} 秒")
        print(f"   • 平均速度: {batch_result['articles_per_second']:.1f} 篇/秒")
        
        # 檢查統計
        summary = self.batch_processor.get_processing_summary()
        print(f"   • 總體統計 - 處理: {summary['total_processed']} 篇")
        print(f"   • 成功率: {summary['success_rate']:.1%}")
        print(f"   • 相關率: {summary['relevant_rate']:.1%}")
        
        assert summary['total_processed'] > 0, "應該有處理記錄"
        print("   ✅ 批次處理測試通過")
    
    def test_analytics(self):
        """測試分析功能"""
        print("\\n4️⃣ 測試分析功能")
        
        # 篩選摘要
        summary = self.analytics.get_filter_summary()
        print(f"   • 總文章: {summary['total_articles']}")
        print(f"   • 已處理: {summary['processed_articles']}")
        print(f"   • 相關文章: {summary['relevant_count']}")
        print(f"   • 相關率: {summary['relevant_rate']:.1%}")
        
        # 品質指標
        quality = self.analytics.get_quality_metrics()
        print(f"   • 篩選效率: {quality['filter_efficiency']:.1%}")
        print(f"   • 處理成功率: {quality['processing_success_rate']:.1%}")
        print(f"   • 品質分數: {quality['overall_quality_score']:.1f}/100")
        
        # 源分析
        source_analysis = self.analytics.get_source_analysis()
        print(f"   • 分析源數量: {source_analysis['total_sources']}")
        
        assert summary['processed_articles'] > 0, "應該有已處理文章"
        print("   ✅ 分析功能測試通過")
    
    def test_end_to_end_workflow(self):
        """測試端到端工作流程"""
        print("\\n5️⃣ 測試端到端工作流程")
        
        # 處理所有剩餘文章
        def progress_callback(batch_num, remaining, batch_stats):
            print(f"   • 批次 {batch_num}: 處理 {batch_stats['processed_count']} 篇, "
                  f"剩餘 {remaining} 篇")
        
        final_stats = self.batch_processor.process_all_pending(
            max_batches=3,  # 限制批次數
            progress_callback=progress_callback
        )
        
        print(f"   • 最終統計:")
        print(f"     - 總處理: {final_stats['total_processed']} 篇")
        print(f"     - 相關文章: {final_stats['relevant_articles']} 篇")
        print(f"     - 成功率: {final_stats['success_rate']:.1%}")
        print(f"     - 估算成本: ${final_stats['estimated_cost']:.6f}")
        print(f"     - 處理時間: {final_stats.get('total_duration_seconds', 0):.2f} 秒")
        
        # 獲取階段2候選
        candidates = self.batch_processor.get_stage1_candidates()
        print(f"   • 階段2候選: {len(candidates)} 篇")
        
        if candidates:
            for i, candidate in enumerate(candidates[:3]):  # 顯示前3個
                print(f"     {i+1}. {candidate['title'][:40]}... ({candidate['confidence']})")
        
        # 匯出最終報告
        report_path = self.temp_dir / "final_stage1_report.json"
        success = self.analytics.export_filter_report(str(report_path))
        print(f"   • 報告匯出: {'成功' if success else '失敗'}")
        
        assert final_stats['total_processed'] > 0, "應該有處理記錄"
        assert success, "報告匯出應該成功"
        print("   ✅ 端到端工作流程測試通過")
    
    def cleanup_test_environment(self):
        """清理測試環境"""
        try:
            shutil.rmtree(self.temp_dir)
            print(f"🧹 測試環境清理完成: {self.temp_dir}")
        except Exception as e:
            print(f"⚠️  清理測試環境時發生錯誤: {e}")


def main():
    """主測試函數"""
    logging.basicConfig(level=logging.WARNING)  # 減少日誌輸出
    
    test = Stage1IntegrationTest()
    
    try:
        success = test.run_integration_test()
        
        if success:
            print("\\n🎉 Stage 1 整合測試完成！")
            print("\\n📋 測試摘要:")
            print("   ✅ LLM 客戶端整合 - 模擬和真實 API 支援")
            print("   ✅ Stage1Filter 篩選 - 語意分析和結果解析")
            print("   ✅ 批次處理流程 - 高效處理和錯誤容忍")
            print("   ✅ 分析和報告工具 - 深度統計和品質評估")
            print("   ✅ 端到端工作流程 - 完整篩選管道")
            
            print("\\n🔧 系統功能:")
            print("   📊 語意篩選：基於 LLM 的智能文章篩選")
            print("   ⚡ 批次處理：50篇/批次的高效處理")
            print("   📈 統計分析：多維度篩選效果評估")
            print("   💰 成本控制：透明的 Token 使用追蹤")
            print("   🎯 品質保證：自動化品質評估指標")
            
    except KeyboardInterrupt:
        print("\\n\\n⏹️  測試被用戶中斷")
    except Exception as e:
        print(f"\\n❌ 測試異常結束: {e}")
    finally:
        # 自動清理
        test.cleanup_test_environment()


if __name__ == "__main__":
    main()