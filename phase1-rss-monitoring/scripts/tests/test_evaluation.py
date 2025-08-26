#!/usr/bin/env python3
"""
評估系統測試腳本
測試評估指標計算的正確性
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

import unittest
import tempfile
import json
from evaluation_system import ProjectEvaluationMetrics

class TestEvaluationSystem(unittest.TestCase):
    """測試評估系統功能"""
    
    def setUp(self):
        """測試前準備"""
        # 使用臨時目錄進行測試
        self.temp_dir = tempfile.mkdtemp()
        self.evaluator = ProjectEvaluationMetrics()
        # 重定向到臨時目錄
        self.evaluator.baseline_data_path = os.path.join(self.temp_dir, "baseline.json")
        self.evaluator.metrics_history_path = os.path.join(self.temp_dir, "history.json")
    
    def test_precision_recall_calculation(self):
        """測試精準度召回率計算"""
        # 測試數據: 2個真陽性, 1個假陽性, 1個假陰性
        test_data = [
            {"manual_label": "positive", "predicted_label": "positive"},  # TP
            {"manual_label": "positive", "predicted_label": "positive"},  # TP
            {"manual_label": "negative", "predicted_label": "positive"},  # FP
            {"manual_label": "positive", "predicted_label": "negative"},  # FN
        ]
        
        metrics = self.evaluator.calculate_precision_recall(test_data)
        
        # 驗證計算結果
        # Precision = TP / (TP + FP) = 2 / (2 + 1) = 0.67
        # Recall = TP / (TP + FN) = 2 / (2 + 1) = 0.67
        # F1 = 2 * (P * R) / (P + R) = 2 * (0.67 * 0.67) / (0.67 + 0.67) = 0.67
        
        self.assertAlmostEqual(metrics["precision"], 2/3, places=2)
        self.assertAlmostEqual(metrics["recall"], 2/3, places=2)
        self.assertAlmostEqual(metrics["f1_score"], 2/3, places=2)
        self.assertEqual(metrics["true_positives"], 2)
        self.assertEqual(metrics["false_positives"], 1)
        self.assertEqual(metrics["false_negatives"], 1)
        
        print("  ✅ 精準度召回率計算正確")
    
    def test_empty_data_handling(self):
        """測試空數據的處理"""
        metrics = self.evaluator.calculate_precision_recall([])
        
        self.assertEqual(metrics["precision"], 0.0)
        self.assertEqual(metrics["recall"], 0.0)
        self.assertEqual(metrics["f1_score"], 0.0)
        
        print("  ✅ 空數據處理正確")
    
    def test_perfect_precision_recall(self):
        """測試完美精準度召回率情況"""
        # 所有預測都是正確的正例
        test_data = [
            {"manual_label": "positive", "predicted_label": "positive"},
            {"manual_label": "positive", "predicted_label": "positive"},
            {"manual_label": "positive", "predicted_label": "positive"},
        ]
        
        metrics = self.evaluator.calculate_precision_recall(test_data)
        
        self.assertEqual(metrics["precision"], 1.0)
        self.assertEqual(metrics["recall"], 1.0)
        self.assertEqual(metrics["f1_score"], 1.0)
        
        print("  ✅ 完美精準度召回率計算正確")
    
    def test_zero_precision_recall(self):
        """測試零精準度召回率情況"""
        # 所有預測都是錯誤的
        test_data = [
            {"manual_label": "negative", "predicted_label": "positive"},  # FP
            {"manual_label": "positive", "predicted_label": "negative"},  # FN
        ]
        
        metrics = self.evaluator.calculate_precision_recall(test_data)
        
        self.assertEqual(metrics["precision"], 0.0)
        self.assertEqual(metrics["recall"], 0.0)
        self.assertEqual(metrics["f1_score"], 0.0)
        
        print("  ✅ 零精準度召回率計算正確")
    
    def test_database_stats_structure(self):
        """測試數據庫統計結構"""
        stats = self.evaluator._get_database_stats()
        
        # 檢查必要的字段
        required_fields = ["total_sources", "total_articles", "total_project_detections", "unique_project_names"]
        for field in required_fields:
            self.assertIn(field, stats)
            self.assertIsInstance(stats[field], int)
            self.assertGreaterEqual(stats[field], 0)
        
        print("  ✅ 數據庫統計結構正確")
    
    def test_detection_rate_calculation(self):
        """測試檢測率計算"""
        detection_rate = self.evaluator._calculate_detection_rate()
        
        # 檢測率應該是非負數
        self.assertGreaterEqual(detection_rate, 0.0)
        self.assertIsInstance(detection_rate, float)
        
        print(f"  ✅ 檢測率計算正確: {detection_rate:.3f}")
    
    def test_confidence_evaluation(self):
        """測試信心度評估"""
        confidence_stats = self.evaluator.evaluate_confidence_levels()
        
        # 檢查結構
        for confidence, data in confidence_stats.items():
            self.assertIn(confidence, ['high', 'medium', 'low'])
            self.assertIn('detections', data)
            self.assertIn('unique_projects', data)
            self.assertIn('percentage', data)
            
            # 檢查數值合理性
            self.assertGreaterEqual(data['detections'], 0)
            self.assertGreaterEqual(data['unique_projects'], 0)
            self.assertGreaterEqual(data['percentage'], 0)
            self.assertLessEqual(data['percentage'], 100)
        
        print("  ✅ 信心度評估結構正確")
    
    def test_keyword_effectiveness_evaluation(self):
        """測試關鍵字有效性評估"""
        keyword_stats = self.evaluator.evaluate_keyword_effectiveness()
        
        # 檢查結構和內容
        for keyword, data in keyword_stats.items():
            self.assertIsInstance(keyword, str)
            self.assertIn('total_matches', data)
            self.assertIn('high_confidence', data)
            self.assertIn('medium_confidence', data)
            self.assertIn('low_confidence', data)
            self.assertIn('effectiveness_ratio', data)
            
            # 檢查數值合理性
            self.assertGreaterEqual(data['effectiveness_ratio'], 0.0)
            self.assertLessEqual(data['effectiveness_ratio'], 1.0)
            
            # 檢查邏輯一致性
            total_calculated = (data['high_confidence'] + 
                              data['medium_confidence'] + 
                              data['low_confidence'])
            self.assertEqual(total_calculated, data['total_matches'])
        
        print(f"  ✅ 關鍵字有效性評估正確，評估了 {len(keyword_stats)} 個關鍵字")
    
    def test_evaluation_report_structure(self):
        """測試評估報告結構"""
        report = self.evaluator.generate_evaluation_report()
        
        # 檢查必要的字段
        required_fields = [
            "generated_at", "database_stats", "confidence_evaluation",
            "keyword_effectiveness", "detection_rate", "recommendations"
        ]
        
        for field in required_fields:
            self.assertIn(field, report)
        
        # 檢查數據類型
        self.assertIsInstance(report["database_stats"], dict)
        self.assertIsInstance(report["confidence_evaluation"], dict)
        self.assertIsInstance(report["keyword_effectiveness"], dict)
        self.assertIsInstance(report["detection_rate"], float)
        self.assertIsInstance(report["recommendations"], list)
        
        print("  ✅ 評估報告結構完整")
    
    def test_recommendations_generation(self):
        """測試改進建議生成"""
        recommendations = self.evaluator._generate_recommendations()
        
        # 檢查建議是否為字符串列表
        self.assertIsInstance(recommendations, list)
        for rec in recommendations:
            self.assertIsInstance(rec, str)
            self.assertGreater(len(rec), 10)  # 建議應該有意義的長度
        
        print(f"  ✅ 生成了 {len(recommendations)} 條改進建議")

def run_evaluation_tests():
    """運行評估系統測試"""
    print("🧪 開始評估系統測試...\n")
    
    # 運行單元測試
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestEvaluationSystem)
    runner = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, 'w'))
    result = runner.run(suite)
    
    # 手動運行測試以獲得詳細輸出
    test_instance = TestEvaluationSystem()
    test_instance.setUp()
    
    tests = [
        ("精準度召回率計算", test_instance.test_precision_recall_calculation),
        ("空數據處理", test_instance.test_empty_data_handling),
        ("完美精準度召回率", test_instance.test_perfect_precision_recall),
        ("零精準度召回率", test_instance.test_zero_precision_recall),
        ("數據庫統計結構", test_instance.test_database_stats_structure),
        ("檢測率計算", test_instance.test_detection_rate_calculation),
        ("信心度評估", test_instance.test_confidence_evaluation),
        ("關鍵字有效性評估", test_instance.test_keyword_effectiveness_evaluation),
        ("評估報告結構", test_instance.test_evaluation_report_structure),
        ("改進建議生成", test_instance.test_recommendations_generation),
    ]
    
    passed = 0
    total = len(tests)
    
    for name, test_func in tests:
        try:
            print(f"🔍 測試 {name}...")
            test_func()
            passed += 1
        except Exception as e:
            print(f"❌ {name} 測試失敗: {e}")
    
    print(f"\n📋 測試結果: {passed}/{total} 通過")
    
    if passed == total:
        print("🎉 所有評估系統測試通過！")
        return True
    else:
        print("❌ 部分測試失敗，請檢查錯誤信息")
        return False

if __name__ == "__main__":
    success = run_evaluation_tests()
    sys.exit(0 if success else 1)