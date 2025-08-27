#!/usr/bin/env python3
"""
Test cases for intelligent error classification system.
"""

import sys
import os
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

import unittest
import urllib.error
from health_utils import classify_error


class TestErrorClassification(unittest.TestCase):
    """Test the intelligent error classification system"""
    
    def test_permanent_http_errors(self):
        """Test permanent HTTP error classification"""
        permanent_codes = [400, 404, 410, 451]
        
        for code in permanent_codes:
            with self.subTest(code=code):
                result = classify_error(code)
                self.assertEqual(result, 'error_perm', f"HTTP {code} should be classified as permanent")
    
    def test_temporary_http_errors(self):
        """Test temporary HTTP error classification"""
        temporary_codes = [429, 500, 502, 503, 504, 520, 521, 522, 523, 524]
        
        for code in temporary_codes:
            with self.subTest(code=code):
                result = classify_error(code)
                self.assertEqual(result, 'error_temp', f"HTTP {code} should be classified as temporary")
    
    def test_auth_http_errors(self):
        """Test authentication HTTP error classification"""
        auth_codes = [401, 403, 407]
        
        for code in auth_codes:
            with self.subTest(code=code):
                result = classify_error(code)
                self.assertEqual(result, 'error_auth', f"HTTP {code} should be classified as auth")
    
    def test_urllib_http_errors(self):
        """Test urllib.error.HTTPError classification"""
        # Mock HTTPError objects
        http_404 = urllib.error.HTTPError(
            url='http://example.com',
            code=404,
            msg='Not Found',
            hdrs=None,
            fp=None
        )
        
        result = classify_error(http_404)
        self.assertEqual(result, 'error_perm', "HTTPError 404 should be classified as permanent")
        
        http_500 = urllib.error.HTTPError(
            url='http://example.com',
            code=500,
            msg='Internal Server Error',
            hdrs=None,
            fp=None
        )
        
        result = classify_error(http_500)
        self.assertEqual(result, 'error_temp', "HTTPError 500 should be classified as temporary")
    
    def test_timeout_errors(self):
        """Test timeout error classification"""
        timeout_messages = [
            "Connection timed out",
            "Read timeout",
            "The operation timed out",
            "timeout error occurred",
            "Request timed out"
        ]
        
        for message in timeout_messages:
            with self.subTest(message=message):
                result = classify_error(message)
                self.assertEqual(result, 'error_temp', f"'{message}' should be classified as temporary")
    
    def test_dns_permanent_errors(self):
        """Test DNS permanent error classification"""
        dns_permanent = [
            "NXDOMAIN",
            "domain not found",
            "Name not found",
            "The specified domain does not exist"
        ]
        
        for message in dns_permanent:
            with self.subTest(message=message):
                result = classify_error(message)
                self.assertEqual(result, 'error_perm', f"'{message}' should be classified as permanent")
    
    def test_dns_temporary_errors(self):
        """Test DNS temporary error classification"""
        dns_temporary = [
            "Temporary failure in name resolution",
            "DNS lookup failed",
            "Name resolution temporarily failed"
        ]
        
        for message in dns_temporary:
            with self.subTest(message=message):
                result = classify_error(message)
                self.assertEqual(result, 'error_temp', f"'{message}' should be classified as temporary")
    
    def test_network_errors(self):
        """Test network error classification"""
        # Temporary network errors
        temp_network = [
            "Connection reset by peer",
            "Connection aborted",
            "Network unreachable",
            "Service temporarily unavailable"
        ]
        
        for message in temp_network:
            with self.subTest(message=message):
                result = classify_error(message)
                self.assertEqual(result, 'error_temp', f"'{message}' should be classified as temporary")
    
    def test_ssl_errors(self):
        """Test SSL error classification"""
        ssl_permanent = [
            "Certificate verify failed",
            "Certificate has expired",
            "SSL certificate problem"
        ]
        
        for message in ssl_permanent:
            with self.subTest(message=message):
                result = classify_error(message)
                self.assertEqual(result, 'error_perm', f"'{message}' should be classified as permanent")
    
    def test_auth_string_errors(self):
        """Test authentication string error classification"""
        auth_messages = [
            "Authentication required",
            "Access denied",
            "Unauthorized access",
            "Authorization failed"
        ]
        
        for message in auth_messages:
            with self.subTest(message=message):
                result = classify_error(message)
                self.assertEqual(result, 'error_auth', f"'{message}' should be classified as auth")
    
    def test_unknown_errors(self):
        """Test unknown error classification defaults to generic"""
        unknown_errors = [
            "Some random error message",
            "Unknown protocol error",
            Exception("Random exception"),
            999,  # Unknown HTTP code
        ]
        
        for error in unknown_errors:
            with self.subTest(error=error):
                result = classify_error(error)
                self.assertEqual(result, 'error', f"'{error}' should default to generic error")
    
    def test_case_insensitive_matching(self):
        """Test that string matching is case-insensitive"""
        result1 = classify_error("CONNECTION TIMEOUT")
        result2 = classify_error("connection timeout")
        result3 = classify_error("Connection Timeout")
        
        self.assertEqual(result1, 'error_temp')
        self.assertEqual(result2, 'error_temp')
        self.assertEqual(result3, 'error_temp')
        self.assertEqual(result1, result2)
        self.assertEqual(result2, result3)


def run_tests():
    """執行所有錯誤分類測試"""
    print("🧪 執行智能錯誤分類系統測試...")
    print("=" * 60)
    
    # 執行測試並捕獲結果
    suite = unittest.TestLoader().loadTestsFromTestCase(TestErrorClassification)
    runner = unittest.TextTestRunner(verbosity=2, stream=sys.stdout)
    result = runner.run(suite)
    
    print("\n" + "=" * 60)
    
    # 明確的測試結果摘要
    if result.wasSuccessful():
        print("✅ 所有錯誤分類測試通過！")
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
    
    print("\n💡 錯誤分類邏輯:")
    print("   - error_perm: 404, 410, NXDOMAIN → 快速禁用 (3天, 2次)")
    print("   - error_temp: timeout, 5xx, DNS失敗 → 長期觀察 (14天, 5次)")  
    print("   - error_auth: 401, 403 → 人工檢查")
    print("   - error: 其他錯誤 → 通用處理")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    run_tests()