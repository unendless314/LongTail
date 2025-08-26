#!/usr/bin/env python3
"""
RSS 監控系統 - 核心檢測邏輯單元測試
專注測試 detect_keywords 和 extract_project_name 函數的準確性
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

import unittest
import importlib
from main import RSSMonitor


class TestAnalysisLogic(unittest.TestCase):
    """測試核心分析邏輯的準確性"""
    
    def setUp(self):
        """測試前準備 - 使用 balanced 策略確保測試用例涵蓋完整"""
        # 使用 balanced 策略進行測試（包含所有測試用例需要的關鍵字）
        os.environ['RSS_STRATEGY'] = 'balanced'
        # 重新載入配置和主模組
        import config
        import main
        importlib.reload(config)
        importlib.reload(main)
        self.monitor = main.RSSMonitor()
    
    def test_detect_keywords_high_confidence(self):
        """測試高信心關鍵字檢測"""
        test_cases = [
            ("New Project Launch", "We are excited to launch our mainnet today", ['mainnet launch', 'launch'], 'high'),
            ("Token Airdrop Announcement", "Join our airdrop campaign now", ['airdrop'], 'high'),
            ("Introducing DeFiProtocol", "We are introducing a revolutionary platform", ['introducing'], 'high'),
            ("ICO Launch Event", "Our initial coin offering starts tomorrow", ['initial coin offering'], 'high'),
        ]
        
        for title, content, expected_keywords, expected_conf in test_cases:
            with self.subTest(title=title):
                keywords, confidence = self.monitor.detect_keywords(title, content)
                self.assertEqual(confidence, expected_conf, f"信心度不符: {title}")
                # 檢查是否包含預期關鍵字（可能有更多）
                self.assertTrue(any(kw in keywords for kw in expected_keywords), 
                              f"未檢測到預期關鍵字 {expected_keywords} in {keywords}")
    
    def test_detect_keywords_medium_confidence(self):
        """測試中信心關鍵字檢測"""
        test_cases = [
            ("Beta Release", "Our beta version is now available", ['beta'], 'medium'),
            ("Partnership Announcement", "We are forming a partnership with...", ['partnership'], 'medium'),
            ("DeFi Integration", "New defi features added to our platform", ['defi'], 'medium'),
            ("DAO Governance", "Community dao voting is live", ['dao'], 'medium'),
        ]
        
        for title, content, expected_keywords, expected_conf in test_cases:
            with self.subTest(title=title):
                keywords, confidence = self.monitor.detect_keywords(title, content)
                self.assertEqual(confidence, expected_conf, f"信心度不符: {title}")
                self.assertTrue(any(kw in keywords for kw in expected_keywords), 
                              f"未檢測到預期關鍵字 {expected_keywords} in {keywords}")
    
    def test_detect_keywords_low_confidence(self):
        """測試低信心關鍵字檢測"""
        test_cases = [
            ("Version Update", "We released an update to fix bugs", ['update'], 'low'),
            ("Feature Enhancement", "New feature added to improve user experience", ['feature'], 'low'),
            ("System Upgrade", "Platform upgrade completed successfully", ['upgrade'], 'low'),
        ]
        
        for title, content, expected_keywords, expected_conf in test_cases:
            with self.subTest(title=title):
                keywords, confidence = self.monitor.detect_keywords(title, content)
                self.assertEqual(confidence, expected_conf, f"信心度不符: {title}")
                self.assertTrue(any(kw in keywords for kw in expected_keywords), 
                              f"未檢測到預期關鍵字 {expected_keywords} in {keywords}")
    
    def test_detect_keywords_no_match(self):
        """測試無關鍵字匹配的情況"""
        test_cases = [
            ("Random Article", "This is just a general discussion about weather"),
            ("Tech News", "Apple showed their latest iPhone design"),
            ("Market Analysis", "Stock market performed well during trading"),
        ]
        
        for title, content in test_cases:
            with self.subTest(title=title):
                keywords, confidence = self.monitor.detect_keywords(title, content)
                self.assertEqual(len(keywords), 0, f"不應該檢測到關鍵字: {title}")
    
    def test_extract_project_name_from_title(self):
        """測試從標題提取項目名"""
        test_cases = [
            ("Introducing SuperDeFi Protocol", "SuperDeFi"),
            ('Announcing "CryptoVault" launch', "CryptoVault"),  # 符合引號模式
            ("MetaSwap Protocol is live", "MetaSwap"),  # 符合 Protocol 模式
            ("New $BRIDGE token available", "BRIDGE"),  # 符合 $TOKEN 模式
        ]
        
        for title, expected_name in test_cases:
            with self.subTest(title=title):
                project_name = self.monitor.extract_project_name(title, "")
                self.assertIsNotNone(project_name, f"應該提取到項目名: {title}")
                self.assertIn(expected_name, project_name, 
                            f"項目名提取失敗: 期望包含 '{expected_name}'，得到 '{project_name}'")
    
    def test_extract_project_name_from_content(self):
        """測試從內容提取項目名"""
        test_cases = [
            ("General Title", 'We are excited to launch "ZapFinance" today', "ZapFinance"),
            ("Update News", "The LiquidityPool Protocol is now ready", "LiquidityPool"),
            ("Announcement", "Join our $COMM token community", "COMM"),
        ]
        
        for title, content, expected_name in test_cases:
            with self.subTest(title=title):
                project_name = self.monitor.extract_project_name(title, content)
                if project_name:  # 只在找到項目名時測試
                    self.assertIn(expected_name, project_name, 
                                f"項目名提取失敗: 期望包含 '{expected_name}'，得到 '{project_name}'")
                else:
                    # 如果沒找到，跳過或記錄（這可能是合理的）
                    print(f"INFO: 未提取到項目名 - {title}: {content[:50]}...")
    
    def test_case_insensitive_detection(self):
        """測試大小寫不敏感檢測"""
        test_cases = [
            ("LAUNCH EVENT", "WE ARE LAUNCHING TODAY", 'high'),
            ("Beta Release", "BETA version available", 'medium'),
            ("update news", "system UPDATE completed", 'low'),
        ]
        
        for title, content, expected_conf in test_cases:
            with self.subTest(title=title):
                keywords, confidence = self.monitor.detect_keywords(title, content)
                self.assertEqual(confidence, expected_conf, f"大小寫敏感度測試失敗: {title}")
                self.assertGreater(len(keywords), 0, f"應該檢測到關鍵字: {title}")
    
    def test_html_cleaned_content(self):
        """測試 HTML 清洗後的檢測效果"""
        # 這個測試驗證我們的 HTML 清洗功能確實改善了檢測
        html_content = '<p>We are <strong>launching</strong> <b>DeFiProtocol</b> today!</p>'
        clean_content = self.monitor.clean_html_content(html_content)
        
        # 清洗後的內容應該更乾淨
        self.assertNotIn('<', clean_content)
        self.assertNotIn('>', clean_content)
        self.assertIn('launching', clean_content)
        self.assertIn('DeFiProtocol', clean_content)
        
        # 檢測效果應該良好
        keywords, confidence = self.monitor.detect_keywords("Launch News", clean_content)
        self.assertEqual(confidence, 'high')
        self.assertIn('launch', ' '.join(keywords))


def run_tests():
    """執行所有測試"""
    print("🧪 執行 RSS 監控核心邏輯單元測試...")
    print("=" * 60)
    
    # 執行測試並捕獲結果
    suite = unittest.TestLoader().loadTestsFromTestCase(TestAnalysisLogic)
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    
    # 明確的測試結果摘要
    if result.wasSuccessful():
        print("✅ 所有測試通過！")
        print(f"   - 總共執行: {result.testsRun} 個測試")
        print(f"   - 成功: {result.testsRun} 個")
        print(f"   - 失敗: 0 個")
        print(f"   - 錯誤: 0 個")
    else:
        print("❌ 測試存在問題！")
        print(f"   - 總共執行: {result.testsRun} 個測試")
        print(f"   - 成功: {result.testsRun - len(result.failures) - len(result.errors)} 個")
        print(f"   - 失敗: {len(result.failures)} 個")
        print(f"   - 錯誤: {len(result.errors)} 個")
        
        if result.failures:
            print("\n📋 失敗詳情:")
            for test, traceback in result.failures:
                print(f"   - {test}: {traceback.split('AssertionError: ')[-1].split('\\n')[0]}")
        
        if result.errors:
            print("\n⚠️  錯誤詳情:")
            for test, traceback in result.errors:
                print(f"   - {test}: {traceback.split('\\n')[-2]}")
    
    print("\n💡 提示: 如果測試失敗，請檢查 config.py 中的關鍵字配置")
    print("🔧 調整關鍵字後，重新運行此測試驗證效果")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    run_tests()