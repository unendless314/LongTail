#!/usr/bin/env python3
"""
統一批次處理管理器
提供階段1和階段2的統一管理介面和用戶友好的控制功能
"""

import sqlite3
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum
from pathlib import Path
import sys
from utils.db import connect_db

# 移除多餘的路徑變更，依賴上層入口將 src 加入 PYTHONPATH

try:
    from stage1.stage1_filter import Stage1Filter
    from stage1.stage1_batch_processor import Stage1BatchProcessor
    from stage1.stage1_analytics import Stage1Analytics
    from stage1.llm_client import create_llm_client
except ImportError as e:
    print(f"❌ 無法導入 Stage1 模組: {e}")
    print("請確認 src/stage1/ 目錄下的模組完整性")
    sys.exit(1)


class ProcessingStage(Enum):
    STAGE1 = 1
    STAGE2 = 2


class BatchProcessor:
    """統一批次處理管理器"""
    
    def __init__(self, db_path: str, stage1_processor=None, stage2_processor=None):
        self.db_path = db_path
        self.stage1_processor = stage1_processor
        self.stage2_processor = stage2_processor
        
        # 驗證資料庫存在
        if not Path(db_path).exists():
            raise FileNotFoundError(f"資料庫檔案不存在: {db_path}")
    
    def get_system_status(self) -> Dict:
        """獲取整體系統處理狀態"""
        with connect_db(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            
            # 總體文章統計
            cursor = conn.execute("""
                SELECT 
                    COUNT(*) as total_articles,
                    COUNT(CASE WHEN stage1_processed = TRUE THEN 1 END) as stage1_completed,
                    COUNT(CASE WHEN stage1_processed = FALSE THEN 1 END) as stage1_pending,
                    COUNT(CASE WHEN stage2_processed = TRUE THEN 1 END) as stage2_completed
                FROM articles_index
            """)
            
            stats = dict(cursor.fetchone())
            
            # 階段1結果統計
            cursor = conn.execute("""
                SELECT stage1_result, COUNT(*) as count
                FROM articles_index 
                WHERE stage1_processed = TRUE
                GROUP BY stage1_result
            """)
            
            stage1_results = {row['stage1_result']: row['count'] 
                            for row in cursor.fetchall()}
            
            # 階段2候選文章
            cursor = conn.execute("""
                SELECT COUNT(*) as stage2_candidates
                FROM articles_index 
                WHERE stage1_result = 'relevant' 
                AND stage1_confidence IN ('high', 'medium')
                AND stage2_processed = FALSE
            """)
            
            stage2_candidates = cursor.fetchone()['stage2_candidates']
            
            return {
                'total_articles': stats['total_articles'],
                'stage1': {
                    'completed': stats['stage1_completed'],
                    'pending': stats['stage1_pending'],
                    'results_distribution': stage1_results
                },
                'stage2': {
                    'candidates': stage2_candidates,
                    'completed': stats['stage2_completed']
                },
                'overall_progress': {
                    'stage1_progress': stats['stage1_completed'] / stats['total_articles'] if stats['total_articles'] > 0 else 0,
                    'stage2_progress': stats['stage2_completed'] / stage2_candidates if stage2_candidates > 0 else 0
                }
            }
    
    def recommend_next_action(self) -> Dict:
        """基於當前狀態推薦下一步操作"""
        status = self.get_system_status()
        
        if status['stage1']['pending'] > 0:
            return {
                'action': 'run_stage1',
                'priority': 'high',
                'message': f"建議執行階段1篩選，還有 {status['stage1']['pending']} 篇文章待處理",
                'estimated_batches': (status['stage1']['pending'] + 49) // 50  # 向上取整
            }
        elif status['stage2']['candidates'] > 0:
            return {
                'action': 'run_stage2', 
                'priority': 'medium',
                'message': f"建議執行階段2分析，有 {status['stage2']['candidates']} 篇候選文章",
                'estimated_batches': (status['stage2']['candidates'] + 9) // 10
            }
        else:
            return {
                'action': 'export_results',
                'priority': 'low',
                'message': "所有處理已完成，建議匯出最終結果",
                'estimated_batches': 0
            }


class InteractiveBatchController:
    """互動式批次控制器"""
    
    def __init__(self, batch_processor: BatchProcessor):
        self.processor = batch_processor
    
    def run_interactive_processing(self):
        """執行互動式處理流程"""
        print("=== Phase 8 智能篩選系統 ===\n")
        
        while True:
            try:
                # 顯示當前狀態
                status = self.processor.get_system_status()
                self._display_status(status)
                
                # 獲取推薦操作
                recommendation = self.processor.recommend_next_action()
                self._display_recommendation(recommendation)
                
                # 用戶選擇
                action = self._get_user_choice()
                
                if action == 'quit':
                    print("👋 退出系統")
                    break
                elif action == 'status':
                    continue
                elif action == 'stage1':
                    if self.processor.stage1_processor:
                        self._run_stage1_interactive()
                    else:
                        print("❌ 階段1處理器未初始化")
                elif action == 'stage1-auto':
                    if self.processor.stage1_processor:
                        self._run_stage1_auto()
                    else:
                        print("❌ 階段1處理器未初始化")
                elif action == 'stage2':
                    if self.processor.stage2_processor:
                        self._run_stage2_interactive()
                    else:
                        print("⚠️  階段2處理器尚未實現")
                elif action == 'export':
                    self._export_results()
                else:
                    print("❌ 無效選擇，請重新輸入")
                    
            except KeyboardInterrupt:
                print("\n\n⏹️  用戶中斷操作")
                break
            except Exception as e:
                print(f"\n❌ 系統錯誤: {e}")
                continue
    
    def _display_status(self, status: Dict):
        """顯示系統狀態"""
        print("📊 系統狀態")
        print(f"   總文章數: {status['total_articles']:,}")
        print(f"   階段1: {status['stage1']['completed']:,} 已完成, {status['stage1']['pending']:,} 待處理")
        print(f"   階段2: {status['stage2']['completed']:,} 已完成, {status['stage2']['candidates']:,} 候選")
        
        # 顯示階段1結果分佈
        if status['stage1']['results_distribution']:
            print("   篩選結果: ", end="")
            results = []
            for result, count in status['stage1']['results_distribution'].items():
                results.append(f"{result}={count}")
            print(", ".join(results))
        
        print()
    
    def _display_recommendation(self, recommendation: Dict):
        """顯示推薦操作"""
        priority_icons = {'high': '🔥', 'medium': '⚡', 'low': '💡'}
        icon = priority_icons.get(recommendation['priority'], '📝')
        
        print(f"{icon} 推薦操作: {recommendation['message']}")
        if recommendation['estimated_batches'] > 0:
            print(f"   預估批次: {recommendation['estimated_batches']} 個")
        print()
    
    def _get_user_choice(self) -> str:
        """獲取用戶選擇"""
        print("請選擇操作:")
        print("  1) 手動執行階段1篩選 (stage1)")
        print("  1a) 自動執行階段1篩選 (stage1-auto)")
        print("  2) 執行階段2分析 (stage2)")
        print("  3) 匯出結果 (export)")
        print("  4) 查看狀態 (status)")
        print("  5) 退出 (quit)")
        
        choice = input("\n輸入選擇: ").strip().lower()
        
        choice_mapping = {
            '1': 'stage1', 'stage1': 'stage1',
            '1a': 'stage1-auto', 'stage1-auto': 'stage1-auto',
            '2': 'stage2', 'stage2': 'stage2', 
            '3': 'export', 'export': 'export',
            '4': 'status', 'status': 'status',
            '5': 'quit', 'quit': 'quit', 'exit': 'quit'
        }
        
        return choice_mapping.get(choice, 'invalid')
    
    def _run_stage1_interactive(self):
        """互動式執行階段1"""
        print("\n🔍 開始階段1篩選...")
        
        pending_count = self.processor.stage1_processor.get_pending_articles_count()
        if pending_count == 0:
            print("✅ 沒有待處理的文章")
            return
        
        estimated_batches = (pending_count + 49) // 50
        print(f"待處理文章: {pending_count:,} 篇")
        print(f"預估批次: {estimated_batches} 個")
        
        confirm = input("\n是否開始批次處理？(y/n): ").strip().lower()
        if confirm != 'y':
            print("❌ 取消處理")
            return
        
        processed_batches = 0
        while True:
            # 處理一個批次
            print(f"\n📊 處理批次 {processed_batches + 1}...")
            result = self.processor.stage1_processor.process_batch()
            
            if result['status'] == 'no_pending_articles':
                print("\n✅ 階段1處理完成!")
                break
            
            processed_batches += 1
            self._display_batch_result(result, processed_batches, 1)
            
            # 用戶確認繼續
            remaining = self.processor.stage1_processor.get_pending_articles_count()
            if remaining > 0:
                continue_choice = input(f"\n剩餘 {remaining} 篇文章，是否繼續下一批次？(y/n/s=狀態): ").strip().lower()
                if continue_choice == 'n':
                    print("⏸️  暫停處理")
                    break
                elif continue_choice == 's':
                    status = self.processor.get_system_status()
                    self._display_status(status)
                    continue_choice = input("是否繼續？(y/n): ").strip().lower()
                    if continue_choice != 'y':
                        break
    
    def _run_stage1_auto(self):
        """自動執行階段1（無人工確認）"""
        print("\n🤖 開始階段1自動篩選...")
        
        pending_count = self.processor.stage1_processor.get_pending_articles_count()
        if pending_count == 0:
            print("✅ 沒有待處理的文章")
            return
        
        estimated_batches = (pending_count + 49) // 50
        print(f"待處理文章: {pending_count:,} 篇")
        print(f"預估批次: {estimated_batches} 個")
        print("🚀 自動模式：將連續處理所有批次直到完成\n")
        
        processed_batches = 0
        total_processed = 0
        total_relevant = 0
        start_time = datetime.now()
        
        while True:
            # 處理一個批次
            print(f"📊 處理批次 {processed_batches + 1}...")
            result = self.processor.stage1_processor.process_batch()
            
            if result['status'] == 'no_pending_articles':
                print("\n✅ 階段1自動處理完成!")
                break
            
            processed_batches += 1
            total_processed += result['processed_count']
            total_relevant += result.get('relevant_count', 0)
            
            self._display_batch_result(result, processed_batches, 1)
            
            # 顯示進度摘要
            remaining = self.processor.stage1_processor.get_pending_articles_count()
            if remaining > 0:
                elapsed = (datetime.now() - start_time).total_seconds()
                avg_time_per_batch = elapsed / processed_batches
                estimated_remaining_time = avg_time_per_batch * ((remaining + 49) // 50)
                
                print(f"   📈 進度: {total_processed:,} 已處理, {remaining:,} 剩餘")
                print(f"   🎯 發現相關: {total_relevant} 篇")
                print(f"   ⏱️  預估剩餘時間: {estimated_remaining_time:.0f} 秒")
                print("   " + "="*50)
        
        # 最終摘要
        total_time = (datetime.now() - start_time).total_seconds()
        print(f"\n🎉 自動處理完成摘要:")
        print(f"   📊 總批次: {processed_batches}")
        print(f"   📝 總處理: {total_processed:,} 篇")
        print(f"   🎯 發現相關: {total_relevant} 篇")
        print(f"   ⏱️  總耗時: {total_time:.1f} 秒")
        print(f"   🚀 平均速度: {total_processed/total_time:.1f} 篇/秒")
    
    def _run_stage2_interactive(self):
        """互動式執行階段2 (待實現)"""
        print("\n🔬 階段2分析功能尚未實現")
        print("   當前版本專注於階段1篩選功能")
        print("   階段2將在後續版本中提供")
    
    def _display_batch_result(self, result: Dict, batch_num: int, stage: int):
        """顯示批次處理結果"""
        stage_name = f"階段{stage}"
        print(f"\n📋 {stage_name} 批次 {batch_num} 結果:")
        print(f"   ✅ 處理: {result['processed_count']} 篇")
        print(f"   🎯 成功: {result['successful_count']} 篇")
        
        if stage == 1:
            print(f"   📊 相關: {result['relevant_count']} 篇")
            if result.get('irrelevant_count', 0) > 0:
                print(f"   ❌ 無關: {result['irrelevant_count']} 篇")
            if result.get('uncertain_count', 0) > 0:
                print(f"   ❓ 不確定: {result['uncertain_count']} 篇")
        
        print(f"   ⏱️  耗時: {result['processing_time']:.2f} 秒")
        print(f"   🚀 速度: {result['articles_per_second']:.1f} 篇/秒")
        
        if result.get('error_count', 0) > 0:
            print(f"   ⚠️  錯誤: {result['error_count']} 篇")
    
    def _export_results(self):
        """匯出處理結果"""
        print("\n📤 匯出處理結果...")
        
        try:
            # 創建結果目錄
            results_dir = Path("data/results")
            results_dir.mkdir(exist_ok=True)
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            # 匯出階段1結果
            if self.processor.stage1_processor:
                analytics = Stage1Analytics(self.processor.db_path)
                stage1_report_path = results_dir / f"stage1_report_{timestamp}.json"
                
                success = analytics.export_filter_report(str(stage1_report_path))
                if success:
                    print(f"   ✅ 階段1報告: {stage1_report_path}")
                else:
                    print(f"   ❌ 階段1報告匯出失敗")
            
            # 匯出系統狀態摘要
            status = self.processor.get_system_status()
            status_path = results_dir / f"system_status_{timestamp}.json"
            
            import json
            with open(status_path, 'w', encoding='utf-8') as f:
                json.dump(status, f, indent=2, ensure_ascii=False, default=str)
            print(f"   ✅ 系統狀態: {status_path}")
            
            print("\n📁 所有報告已匯出至 data/results/ 目錄")
            
        except Exception as e:
            print(f"   ❌ 匯出失敗: {e}")


def create_batch_processor(db_path: str = "", 
                          llm_provider: str = "mock", api_key: str = "") -> BatchProcessor:
    """創建批次處理器實例"""
    try:
        # 導入配置模組
        import sys
        from pathlib import Path
        sys.path.append(str(Path(__file__).parent.parent))
        from config import config
        
        # 使用配置中的資料庫路徑，如果沒有指定的話
        if not db_path:
            storage_config = config.get_storage_config()
            db_path = storage_config['database_path']
        
        # 如果沒有提供 API key，嘗試從配置讀取
        if not api_key and llm_provider != "mock":
            api_key = config.get_api_key(llm_provider)
            
            if not api_key:
                print(f"⚠️  未找到 {llm_provider.upper()} API key")
                print("💡 請使用以下方法設定 API key:")
                print(f"   1. 環境變量: export {llm_provider.upper()}_API_KEY=your_key")
                print("   2. 配置檔案: python3 config.py --setup")
                print("   3. 命令行參數: --api-key your_key")
                raise ValueError(f"缺少 {llm_provider.upper()} API key")
        
        # 獲取 LLM 和處理配置
        llm_config = config.get_llm_config(llm_provider)
        processing_config = config.get_processing_config("stage1")
        
        # 初始化 Stage1 組件
        llm_client = create_llm_client(
            llm_provider, 
            api_key, 
            llm_config.get('model', ''), 
            llm_config.get('rate_limit', 60)
        )
        stage1_filter = Stage1Filter(
            llm_client,
            db_path,
            system_prompt=llm_config.get('system_prompt', ''),
            max_tokens=llm_config.get('max_tokens')  # do not hardcode fallback; Stage1Filter will decide
        )
        stage1_processor = Stage1BatchProcessor(
            db_path, 
            stage1_filter, 
            batch_size=processing_config.get('batch_size', 50)
        )
        
        # Stage2 處理器暫時為 None
        stage2_processor = None
        
        return BatchProcessor(db_path, stage1_processor, stage2_processor)
        
    except Exception as e:
        print(f"❌ 批次處理器初始化失敗: {e}")
        raise


def main():
    """主函數 - 啟動互動式批次處理介面"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Phase 8 智能篩選系統 - 批次處理控制台')
    parser.add_argument('--db', default='data/index.db', help='資料庫檔案路徑')
    parser.add_argument('--llm', choices=['openai', 'claude', 'mock'], 
                       default='mock', help='LLM 提供商選擇')
    parser.add_argument('--api-key', help='API 金鑰 (覆蓋配置檔案設定)')
    
    args = parser.parse_args()
    
    try:
        print("🚀 初始化批次處理系統...")
        batch_processor = create_batch_processor(args.db, args.llm, args.api_key or "")
        
        print("✅ 系統初始化完成")
        print(f"📁 資料庫: {args.db}")
        print(f"🤖 LLM: {args.llm}\n")
        
        controller = InteractiveBatchController(batch_processor)
        controller.run_interactive_processing()
        
    except FileNotFoundError as e:
        print(f"❌ 檔案錯誤: {e}")
        print("💡 請先運行 python3 scripts/init_database.py 初始化資料庫")
    except Exception as e:
        print(f"❌ 系統啟動失敗: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
