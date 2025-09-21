# 批次處理模組

## 模組職責
統一管理階段1和階段2的批次處理流程，提供用戶友好的控制介面和進度追蹤。

## 核心功能

### 1. 統一批次管理器

```python
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional
from enum import Enum

class ProcessingStage(Enum):
    STAGE1 = 1
    STAGE2 = 2

class BatchProcessor:
    def __init__(self, db_path: str, stage1_processor, stage2_processor):
        self.db_path = db_path
        self.stage1_processor = stage1_processor
        self.stage2_processor = stage2_processor
    
    def get_system_status(self) -> Dict:
        """獲取整體系統處理狀態"""
        with sqlite3.connect(self.db_path) as conn:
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
```

### 2. 互動式批次控制器

```python
class InteractiveBatchController:
    def __init__(self, batch_processor: BatchProcessor):
        self.processor = batch_processor
    
    def run_interactive_processing(self):
        """執行互動式處理流程"""
        print("=== Phase 8 智能篩選系統 ===\\n")
        
        while True:
            # 顯示當前狀態
            status = self.processor.get_system_status()
            self._display_status(status)
            
            # 獲取推薦操作
            recommendation = self.processor.recommend_next_action()
            self._display_recommendation(recommendation)
            
            # 用戶選擇
            action = self._get_user_choice()
            
            if action == 'quit':
                break
            elif action == 'status':
                continue
            elif action == 'stage1':
                self._run_stage1_interactive()
            elif action == 'stage2':
                self._run_stage2_interactive()
            elif action == 'export':
                self._export_results()
            else:
                print("無效選擇，請重新輸入")
    
    def _display_status(self, status: Dict):
        """顯示系統狀態"""
        print(f"📊 系統狀態")
        print(f"   總文章數: {status['total_articles']:,}")
        print(f"   階段1: {status['stage1']['completed']:,} 已完成, {status['stage1']['pending']:,} 待處理")
        print(f"   階段2: {status['stage2']['completed']:,} 已完成, {status['stage2']['candidates']:,} 候選")
        
        # 顯示階段1結果分佈
        if status['stage1']['results_distribution']:
            print(f"   篩選結果: ", end="")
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
        print("  1) 執行階段1篩選 (stage1)")
        print("  2) 執行階段2分析 (stage2)")
        print("  3) 匯出結果 (export)")
        print("  4) 查看狀態 (status)")
        print("  5) 退出 (quit)")
        
        choice = input("\\n輸入選擇: ").strip().lower()
        
        choice_mapping = {
            '1': 'stage1', 'stage1': 'stage1',
            '2': 'stage2', 'stage2': 'stage2', 
            '3': 'export', 'export': 'export',
            '4': 'status', 'status': 'status',
            '5': 'quit', 'quit': 'quit', 'exit': 'quit'
        }
        
        return choice_mapping.get(choice, 'invalid')
    
    def _run_stage1_interactive(self):
        """互動式執行階段1"""
        print("\\n🔍 開始階段1篩選...")
        
        pending_count = self.processor.stage1_processor.get_pending_articles_count()
        if pending_count == 0:
            print("沒有待處理的文章")
            return
        
        estimated_batches = (pending_count + 49) // 50
        print(f"待處理文章: {pending_count:,} 篇")
        print(f"預估批次: {estimated_batches} 個")
        
        confirm = input("\\n是否開始批次處理？(y/n): ").strip().lower()
        if confirm != 'y':
            return
        
        processed_batches = 0
        while True:
            # 處理一個批次
            result = self.processor.stage1_processor.process_batch()
            
            if result['status'] == 'no_pending_articles':
                print("\\n✅ 階段1處理完成!")
                break
            
            processed_batches += 1
            self._display_batch_result(result, processed_batches, 1)
            
            # 用戶確認繼續
            remaining = self.processor.stage1_processor.get_pending_articles_count()
            if remaining > 0:
                continue_choice = input(f"\\n剩餘 {remaining} 篇文章，是否繼續下一批次？(y/n/s=狀態): ").strip().lower()
                if continue_choice == 'n':
                    break
                elif continue_choice == 's':
                    status = self.processor.get_system_status()
                    self._display_status(status)
    
    def _run_stage2_interactive(self):
        """互動式執行階段2"""
        print("\\n🔬 開始階段2分析...")
        
        candidates_count = self.processor.stage2_processor.get_stage2_candidates_count()
        if candidates_count == 0:
            print("沒有候選文章需要分析")
            return
        
        estimated_batches = (candidates_count + 9) // 10
        print(f"候選文章: {candidates_count:,} 篇")
        print(f"預估批次: {estimated_batches} 個")
        print("⚠️  階段2處理需要較多時間和 API 調用")
        
        confirm = input("\\n是否開始深度分析？(y/n): ").strip().lower()
        if confirm != 'y':
            return
        
        processed_batches = 0
        while True:
            # 處理一個批次
            result = self.processor.stage2_processor.process_stage2_batch()
            
            if result['status'] == 'no_candidates':
                print("\\n✅ 階段2處理完成!")
                break
            
            processed_batches += 1
            self._display_batch_result(result, processed_batches, 2)
            
            # 顯示發現的項目
            if result.get('results'):
                successful_extractions = [r for r in result['results'] 
                                        if r.get('status') != 'error' and r.get('project_name')]
                if successful_extractions:
                    print(f"   🎯 本批次發現項目:")
                    for extraction in successful_extractions[:3]:  # 顯示前3個
                        print(f"      • {extraction.get('project_name', 'Unknown')} ({extraction.get('token_symbol', 'N/A')})")
                    if len(successful_extractions) > 3:
                        print(f"      ... 還有 {len(successful_extractions) - 3} 個項目")
            
            # 用戶確認繼續
            remaining = self.processor.stage2_processor.get_stage2_candidates_count()
            if remaining > 0:
                continue_choice = input(f"\\n剩餘 {remaining} 篇候選文章，是否繼續？(y/n/s=狀態): ").strip().lower()
                if continue_choice == 'n':
                    break
                elif continue_choice == 's':
                    status = self.processor.get_system_status()
                    self._display_status(status)
    
    def _display_batch_result(self, result: Dict, batch_num: int, stage: int):
        """顯示批次處理結果"""
        if result['status'] == 'completed':
            success_rate = result['success_count'] / result['articles_processed'] * 100
            avg_time = result.get('avg_time_per_article', 0)
            
            print(f"   批次 {batch_num} 完成:")
            print(f"   📝 處理: {result['articles_processed']} 篇")
            print(f"   ✅ 成功: {result['success_count']} 篇 ({success_rate:.1f}%)")
            if result['error_count'] > 0:
                print(f"   ❌ 錯誤: {result['error_count']} 篇")
            print(f"   ⏱️  平均: {avg_time:.1f}秒/篇")
        else:
            print(f"   批次 {batch_num} 失敗: {result.get('message', '未知錯誤')}")
    
    def _export_results(self):
        """匯出處理結果"""
        print("\\n📤 匯出結果...")
        
        try:
            # 匯出階段1報告
            from stage1_analytics import Stage1Analytics
            stage1_analytics = Stage1Analytics(self.processor.db_path)
            stage1_report_path = "temp/stage1_final_report.json"
            stage1_analytics.export_filter_report(stage1_report_path)
            print(f"   階段1報告: {stage1_report_path}")
            
            # 匯出項目資料庫
            from stage2_results import Stage2ResultsManager
            results_manager = Stage2ResultsManager(self.processor.db_path)
            projects_db_path = results_manager.export_projects_database()
            projects = results_manager.collect_all_projects()
            
            print(f"   項目資料庫: {projects_db_path}")
            print(f"   發現項目: {len(projects)} 個")
            
            # 簡要統計
            if projects:
                high_confidence = len([p for p in projects if p.get('extraction_confidence') == 'high'])
                print(f"   高信心度項目: {high_confidence} 個")
            
            print("\\n✅ 結果匯出完成!")
            
        except Exception as e:
            print(f"❌ 匯出失敗: {e}")
```

### 3. 自動化批次管理

```python
class AutomatedBatchManager:
    def __init__(self, batch_processor: BatchProcessor, config: Dict):
        self.processor = batch_processor
        self.config = config
    
    def run_full_pipeline(self, auto_confirm: bool = False) -> Dict:
        """執行完整的自動化處理管線"""
        pipeline_start = datetime.now()
        results = {
            'started_at': pipeline_start.isoformat(),
            'stage1_results': None,
            'stage2_results': None,
            'final_stats': None
        }
        
        try:
            print("🚀 開始完整處理管線...")
            
            # 階段1處理
            stage1_results = self._run_stage1_full(auto_confirm)
            results['stage1_results'] = stage1_results
            
            if stage1_results['status'] == 'completed':
                print(f"✅ 階段1完成: 篩選出 {stage1_results.get('relevant_articles', 0)} 篇相關文章")
                
                # 階段2處理
                stage2_results = self._run_stage2_full(auto_confirm)
                results['stage2_results'] = stage2_results
                
                if stage2_results['status'] == 'completed':
                    print(f"✅ 階段2完成: 發現 {stage2_results.get('discovered_projects', 0)} 個項目")
            
            # 生成最終統計
            results['final_stats'] = self.processor.get_system_status()
            results['completed_at'] = datetime.now().isoformat()
            results['total_duration_seconds'] = (datetime.now() - pipeline_start).total_seconds()
            
            print("\\n🎉 完整處理管線完成!")
            self._display_pipeline_summary(results)
            
        except Exception as e:
            results['error'] = str(e)
            results['failed_at'] = datetime.now().isoformat()
            print(f"❌ 處理管線失敗: {e}")
        
        return results
    
    def _run_stage1_full(self, auto_confirm: bool) -> Dict:
        """執行完整階段1處理"""
        pending_count = self.processor.stage1_processor.get_pending_articles_count()
        
        if pending_count == 0:
            return {'status': 'no_pending', 'message': '沒有待處理文章'}
        
        print(f"📋 階段1處理: {pending_count:,} 篇文章")
        
        if not auto_confirm:
            confirm = input("是否繼續？(y/n): ").strip().lower()
            if confirm != 'y':
                return {'status': 'cancelled', 'message': '用戶取消'}
        
        total_processed = 0
        total_success = 0
        batch_count = 0
        
        while True:
            result = self.processor.stage1_processor.process_batch()
            
            if result['status'] == 'no_pending_articles':
                break
                
            batch_count += 1
            total_processed += result['articles_processed']
            total_success += result['success_count']
            
            print(f"   批次 {batch_count}: {result['success_count']}/{result['articles_processed']} 成功")
            
            # 自動化模式下的暫停控制
            if not auto_confirm and batch_count % 5 == 0:  # 每5批次詢問一次
                remaining = self.processor.stage1_processor.get_pending_articles_count()
                if remaining > 0:
                    continue_choice = input(f"剩餘 {remaining} 篇，是否繼續？(y/n): ").strip().lower()
                    if continue_choice != 'y':
                        break
        
        # 獲取相關文章數量
        status = self.processor.get_system_status()
        relevant_count = status['stage1']['results_distribution'].get('relevant', 0)
        
        return {
            'status': 'completed',
            'total_processed': total_processed,
            'total_success': total_success,
            'batches_completed': batch_count,
            'relevant_articles': relevant_count
        }
    
    def _run_stage2_full(self, auto_confirm: bool) -> Dict:
        """執行完整階段2處理"""
        candidates_count = self.processor.stage2_processor.get_stage2_candidates_count()
        
        if candidates_count == 0:
            return {'status': 'no_candidates', 'message': '沒有候選文章'}
        
        print(f"🔬 階段2分析: {candidates_count:,} 篇候選文章")
        
        if not auto_confirm:
            confirm = input("是否繼續深度分析？(y/n): ").strip().lower()
            if confirm != 'y':
                return {'status': 'cancelled', 'message': '用戶取消'}
        
        total_processed = 0
        total_success = 0
        batch_count = 0
        
        while True:
            result = self.processor.stage2_processor.process_stage2_batch()
            
            if result['status'] == 'no_candidates':
                break
                
            batch_count += 1
            total_processed += result['articles_processed']
            total_success += result['success_count']
            
            print(f"   批次 {batch_count}: {result['success_count']}/{result['articles_processed']} 成功")
            
            # 暫停控制
            if not auto_confirm and batch_count % 3 == 0:  # 階段2每3批次詢問
                remaining = self.processor.stage2_processor.get_stage2_candidates_count()
                if remaining > 0:
                    continue_choice = input(f"剩餘 {remaining} 篇候選，是否繼續？(y/n): ").strip().lower()
                    if continue_choice != 'y':
                        break
        
        # 統計發現的項目
        from stage2_results import Stage2ResultsManager
        results_manager = Stage2ResultsManager(self.processor.db_path)
        projects = results_manager.collect_all_projects()
        
        return {
            'status': 'completed',
            'total_processed': total_processed,
            'total_success': total_success,
            'batches_completed': batch_count,
            'discovered_projects': len(projects)
        }
    
    def _display_pipeline_summary(self, results: Dict):
        """顯示管線執行摘要"""
        print("\\n📊 處理摘要:")
        
        duration = results.get('total_duration_seconds', 0)
        hours = int(duration // 3600)
        minutes = int((duration % 3600) // 60)
        
        print(f"   ⏱️  總耗時: {hours}小時 {minutes}分鐘")
        
        if results.get('stage1_results'):
            s1 = results['stage1_results']
            print(f"   📋 階段1: {s1.get('total_processed', 0)} 篇處理, {s1.get('relevant_articles', 0)} 篇相關")
        
        if results.get('stage2_results'):
            s2 = results['stage2_results']  
            print(f"   🔬 階段2: {s2.get('total_processed', 0)} 篇分析, {s2.get('discovered_projects', 0)} 個項目發現")
        
        print(f"   📤 結果儲存在 data/results/ 目錄")
```

## 使用範例

### 互動式處理
```python
# 初始化系統
batch_processor = BatchProcessor(
    db_path="data/index.db",
    stage1_processor=stage1_processor,
    stage2_processor=stage2_processor
)

# 啟動互動式控制器
controller = InteractiveBatchController(batch_processor)
controller.run_interactive_processing()
```

### 自動化處理
```python
# 配置自動化管理器
config = {
    'auto_confirm': False,
    'batch_pause_interval': 5,
    'max_errors_before_stop': 10
}

auto_manager = AutomatedBatchManager(batch_processor, config)

# 執行完整管線
results = auto_manager.run_full_pipeline(auto_confirm=False)
print(f"管線執行結果: {results['status']}")
```

---
**相關模組：**
- [03-STAGE1_FILTER.md](03-STAGE1_FILTER.md) (階段1處理)
- [04-STAGE2_ANALYSIS.md](04-STAGE2_ANALYSIS.md) (階段2處理)
- [06-CONFIG_DEPLOY.md](06-CONFIG_DEPLOY.md) (系統配置)