"""
CostTracker 成本追蹤系統測試
"""

import pytest
import tempfile
import json
import csv
from pathlib import Path
from datetime import datetime, timedelta

from src.core.cost_tracker import (
    CostTracker, BudgetConfig, ModelTier, APICall, CostStatistics,
    BudgetExceededException, create_cost_tracker
)


class TestModelTier:
    """ModelTier 測試"""
    
    def test_model_pricing(self):
        """測試模型定價"""
        # GPT-5-mini 項目標準
        mini = ModelTier.GPT_5_MINI
        assert mini.input_price_per_1k == 0.0003
        assert mini.output_price_per_1k == 0.0003
        
        # GPT-4o 中等價位
        gpt4o = ModelTier.GPT_4O
        assert gpt4o.input_price_per_1k == 0.0025
        assert gpt4o.output_price_per_1k == 0.01
        
        # GPT-4-turbo 最貴
        turbo = ModelTier.GPT_4_TURBO
        assert turbo.input_price_per_1k == 0.01
        assert turbo.output_price_per_1k == 0.03


class TestBudgetConfig:
    """BudgetConfig 測試"""
    
    def test_default_config(self):
        """測試預設配置"""
        config = BudgetConfig()
        
        assert config.total_budget == 50.0
        assert config.warning_threshold == 0.8
        assert config.hard_stop_threshold == 0.95
        assert config.step1_budget_ratio == 0.3
        assert config.step3_budget_ratio == 0.6
        assert config.reserve_budget_ratio == 0.1
    
    def test_invalid_config(self):
        """測試無效配置"""
        # 預算必須大於 0
        with pytest.raises(ValueError, match="總預算必須大於 0"):
            BudgetConfig(total_budget=0)
        
        # 警告閾值必須小於硬停止閾值
        with pytest.raises(ValueError, match="警告閾值必須小於強制停止閾值"):
            BudgetConfig(warning_threshold=0.9, hard_stop_threshold=0.8)


class TestAPICall:
    """APICall 測試"""
    
    def test_api_call_creation(self):
        """測試 API 調用記錄創建"""
        call = APICall(
            timestamp=datetime.now(),
            model="gpt-5-mini",
            call_type="title_analysis",
            input_tokens=1000,
            output_tokens=500,
            total_tokens=1500,
            input_cost=0.15,
            output_cost=0.30,
            total_cost=0.45,
            response_time=2.5,
            success=True,
            batch_id="batch_001",
            batch_size=10,
            articles_processed=10
        )
        
        assert call.model == "gpt-5-mini"
        assert call.call_type == "title_analysis"
        assert call.total_tokens == 1500
        assert call.total_cost == 0.45
        assert call.success is True
    
    def test_to_dict_conversion(self):
        """測試字典轉換"""
        call = APICall(
            timestamp=datetime(2024, 1, 15, 10, 30),
            model="gpt-5-mini",
            call_type="title_analysis",
            input_tokens=1000,
            output_tokens=500,
            total_tokens=1500,
            input_cost=0.15,
            output_cost=0.30,
            total_cost=0.45,
            response_time=2.5,
            success=True
        )
        
        data = call.to_dict()
        
        assert data['timestamp'] == "2024-01-15T10:30:00"
        assert data['model'] == "gpt-5-mini"
        assert data['total_cost'] == 0.45
        assert data['success'] is True


class TestCostStatistics:
    """CostStatistics 測試"""
    
    def test_statistics_properties(self):
        """測試統計屬性"""
        stats = CostStatistics(
            total_cost=10.0,
            total_calls=20,
            successful_calls=18,
            failed_calls=2,
            total_response_time=50.0,
            total_articles_processed=100,
            total_tokens=50000
        )
        
        assert stats.success_rate == 0.9  # 18/20
        assert stats.average_response_time == 2.5  # 50/20
        assert stats.cost_per_call == 10.0 / 18  # 10.0/18
        assert stats.cost_per_article == 0.1  # 10.0/100
        assert stats.tokens_per_dollar == 5000  # 50000/10


class TestCostTracker:
    """CostTracker 測試"""
    
    def test_cost_tracker_creation(self):
        """測試成本追蹤器創建"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "cost.jsonl"
            tracker = CostTracker(log_file=log_file)
            
            assert tracker.model_tier == ModelTier.GPT_5_MINI
            assert tracker.budget_config.total_budget == 50.0
            assert tracker.statistics.total_cost == 0.0
            assert not tracker.is_budget_exceeded
            assert not tracker.is_hard_stopped
    
    def test_calculate_call_cost(self):
        """測試成本計算"""
        tracker = CostTracker(model_tier=ModelTier.GPT_5_MINI)
        
        input_cost, output_cost, total_cost = tracker.calculate_call_cost(1000, 500)
        
        # GPT-5-mini: input $0.30/1M, output $0.30/1M
        expected_input = (1000 / 1000) * 0.0003   # $0.0003
        expected_output = (500 / 1000) * 0.0003   # $0.00015
        expected_total = expected_input + expected_output
        
        assert abs(input_cost - expected_input) < 1e-6
        assert abs(output_cost - expected_output) < 1e-6
        assert abs(total_cost - expected_total) < 1e-6
    
    def test_record_api_call(self):
        """測試記錄 API 調用"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "cost.jsonl"
            tracker = CostTracker(log_file=log_file)
            
            api_call = tracker.record_api_call(
                call_type="title_analysis",
                input_tokens=1000,
                output_tokens=500,
                response_time=2.5,
                batch_id="batch_001",
                articles_processed=10
            )
            
            # 檢查記錄
            assert api_call.call_type == "title_analysis"
            assert api_call.success is True
            assert len(tracker.call_history) == 1
            
            # 檢查統計更新
            assert tracker.statistics.total_calls == 1
            assert tracker.statistics.successful_calls == 1
            assert tracker.statistics.total_cost > 0
            assert tracker.statistics.total_tokens == 1500
            
            # 檢查階段成本更新
            assert tracker.step_costs['step1_title_analysis'] > 0
            
            # 檢查日誌檔案
            assert log_file.exists()
    
    def test_budget_warning(self):
        """測試預算警告"""
        config = BudgetConfig(total_budget=0.2, warning_threshold=0.5, hard_stop_threshold=0.9)  # 更小預算
        tracker = CostTracker(budget_config=config)
        
        # 記錄超過警告閾值的調用 (需要 0.2*0.5=0.1 來觸發警告)
        tracker.record_api_call(
            call_type="title_analysis",
            input_tokens=400000,  # GPT-5-mini 成本約 $0.135，超過 $0.1 警告線
            output_tokens=50000,
            response_time=1.0
        )
        
        assert tracker.is_budget_exceeded
        assert not tracker.is_hard_stopped
    
    def test_budget_hard_stop(self):
        """測試預算硬停止"""
        config = BudgetConfig(total_budget=0.001, warning_threshold=0.7, hard_stop_threshold=0.8)  # 極小預算
        tracker = CostTracker(budget_config=config)
        
        # 應該觸發硬停止
        with pytest.raises(BudgetExceededException):
            tracker.record_api_call(
                call_type="title_analysis", 
                input_tokens=10000,
                output_tokens=5000,
                response_time=1.0
            )
    
    def test_single_call_cost_limit(self):
        """測試單次調用成本限制"""
        config = BudgetConfig(max_cost_per_call=0.001)  # 極小的單次限制
        tracker = CostTracker(budget_config=config)
        
        # 應該觸發單次成本限制
        with pytest.raises(ValueError, match="單次調用成本超過限制"):
            tracker.record_api_call(
                call_type="title_analysis",
                input_tokens=10000,  # 大量 token
                output_tokens=5000,
                response_time=1.0
            )
    
    def test_check_budget_before_call(self):
        """測試調用前預算檢查"""
        config = BudgetConfig(total_budget=1.0, warning_threshold=0.7, hard_stop_threshold=0.8)
        tracker = CostTracker(budget_config=config)
        
        # 小額度應該可以通過
        assert tracker.check_budget_before_call(0.1) is True
        
        # 大額度應該被拒絕
        assert tracker.check_budget_before_call(1.0) is False
    
    def test_step_budget_analysis(self):
        """測試階段預算分析"""
        config = BudgetConfig(total_budget=10.0)
        tracker = CostTracker(budget_config=config)
        
        # 記錄不同階段的調用
        tracker.record_api_call("title_analysis", 1000, 500, 1.0)
        tracker.record_api_call("content_analysis", 2000, 1000, 2.0)
        
        analysis = tracker.get_step_budget_analysis()
        
        assert 'step1_title_analysis' in analysis
        assert 'step3_content_analysis' in analysis
        assert analysis['step1_title_analysis']['allocated'] == 3.0  # 30% of 10
        assert analysis['step3_content_analysis']['allocated'] == 6.0  # 60% of 10
    
    def test_cost_report_generation(self):
        """測試成本報告生成"""
        tracker = CostTracker()
        
        # 記錄一些調用
        tracker.record_api_call("title_analysis", 1000, 500, 1.0, articles_processed=5)
        tracker.record_api_call("content_analysis", 2000, 1000, 2.0, articles_processed=3)
        
        report = tracker.generate_cost_report()
        
        assert 'summary' in report
        assert 'token_usage' in report
        assert 'performance' in report
        assert 'step_breakdown' in report
        assert 'model_config' in report
        
        # 檢查摘要數據
        assert report['summary']['total_cost'] > 0
        assert report['summary']['budget_usage_ratio'] > 0
        assert report['performance']['total_calls'] == 2
        assert report['performance']['success_rate'] == 1.0
    
    def test_save_cost_report(self):
        """測試保存成本報告"""
        with tempfile.TemporaryDirectory() as temp_dir:
            tracker = CostTracker()
            tracker.record_api_call("test", 1000, 500, 1.0)
            
            output_path = Path(temp_dir) / "test_report.json"
            saved_path = tracker.save_cost_report(output_path)
            
            assert saved_path == output_path
            assert saved_path.exists()
            
            # 驗證文件內容
            with open(saved_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                assert 'summary' in data
                assert data['summary']['total_cost'] > 0
    
    def test_export_call_history_csv(self):
        """測試匯出調用歷史 CSV"""
        with tempfile.TemporaryDirectory() as temp_dir:
            tracker = CostTracker()
            
            # 記錄一些調用
            tracker.record_api_call("title_analysis", 1000, 500, 1.0, batch_id="batch_001")
            tracker.record_api_call("content_analysis", 2000, 1000, 2.0, batch_id="batch_002")
            
            output_path = Path(temp_dir) / "calls.csv"
            saved_path = tracker.export_call_history_csv(output_path)
            
            assert saved_path.exists()
            
            # 驗證 CSV 內容
            with open(saved_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.reader(f)
                headers = next(reader)
                rows = list(reader)
                
                assert '時間戳' in headers
                assert '模型' in headers
                assert '總成本' in headers
                assert len(rows) == 2  # 2 次調用


class TestConvenienceFunctions:
    """便利函數測試"""
    
    def test_create_cost_tracker_default(self):
        """測試預設成本追蹤器創建"""
        tracker = create_cost_tracker()
        
        assert tracker.model_tier == ModelTier.GPT_5_MINI
        assert tracker.budget_config.total_budget == 50.0
        assert tracker.budget_config.step1_budget_ratio == 0.3
        assert tracker.budget_config.step3_budget_ratio == 0.6
    
    def test_create_cost_tracker_custom(self):
        """測試自訂成本追蹤器"""
        tracker = create_cost_tracker(
            budget=100.0,
            model="gpt-4o",
            step1_ratio=0.4,
            step3_ratio=0.5
        )
        
        assert tracker.model_tier == ModelTier.GPT_4O
        assert tracker.budget_config.total_budget == 100.0
        assert tracker.budget_config.step1_budget_ratio == 0.4
        assert tracker.budget_config.step3_budget_ratio == 0.5
        assert abs(tracker.budget_config.reserve_budget_ratio - 0.1) < 1e-10  # 浮點數精度問題


class TestIntegration:
    """整合測試"""
    
    def test_complete_cost_tracking_workflow(self):
        """測試完整成本追蹤流程"""
        with tempfile.TemporaryDirectory() as temp_dir:
            log_file = Path(temp_dir) / "cost.jsonl"
            tracker = create_cost_tracker(budget=10.0)
            tracker.log_file = log_file
            
            # 模擬完整的處理流程
            # Step 1: 標題分析 (多次小調用)
            for i in range(3):
                tracker.record_api_call(
                    call_type="title_analysis",
                    input_tokens=500,
                    output_tokens=100,
                    response_time=1.0,
                    batch_id=f"step1_batch_{i}",
                    batch_size=10,
                    articles_processed=10
                )
            
            # Step 3: 內容分析 (少數大調用)
            for i in range(2):
                tracker.record_api_call(
                    call_type="content_analysis",
                    input_tokens=2000,
                    output_tokens=500,
                    response_time=3.0,
                    batch_id=f"step3_batch_{i}",
                    batch_size=5,
                    articles_processed=5
                )
            
            # 驗證統計
            assert tracker.statistics.total_calls == 5
            assert tracker.statistics.successful_calls == 5
            assert tracker.statistics.total_articles_processed == 40  # 3*10 + 2*5
            assert tracker.statistics.total_cost > 0
            
            # 驗證階段成本分配
            step1_cost = tracker.step_costs['step1_title_analysis']
            step3_cost = tracker.step_costs['step3_content_analysis']
            assert step1_cost > 0
            assert step3_cost > 0
            assert step3_cost > step1_cost  # Step 3 應該更昂貴
            
            # 生成報告
            report = tracker.generate_cost_report()
            assert report['summary']['total_cost'] == tracker.statistics.total_cost
            assert report['performance']['cost_per_article'] > 0
            
            # 保存報告和歷史
            report_path = tracker.save_cost_report(Path(temp_dir) / "report.json")
            csv_path = tracker.export_call_history_csv(Path(temp_dir) / "calls.csv")
            
            assert report_path.exists()
            assert csv_path.exists()
            assert log_file.exists()
            
            # 驗證日誌檔案內容
            with open(log_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                assert len(lines) == 5  # 5 次調用
                
                # 檢查第一行
                first_call = json.loads(lines[0])
                assert first_call['call_type'] == 'title_analysis'
                assert first_call['success'] is True


if __name__ == "__main__":
    pytest.main([__file__])