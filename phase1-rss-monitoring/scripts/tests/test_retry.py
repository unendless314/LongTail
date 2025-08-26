#!/usr/bin/env python3
"""
重試機制測試腳本
測試網絡重試和backoff機制的正確性
"""

import time
import logging
import sys
import os
from unittest.mock import patch, Mock
import socket

# Add parent directory to path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))

from retry_utils import (
    RetryConfig, 
    retry_on_failure, 
    retry_rss_fetch,
    is_retryable_error,
    calculate_delay,
    NonRetryableError
)

# 設置測試日誌
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def test_retryable_error_detection():
    """測試可重試錯誤的判斷"""
    print("🔍 測試錯誤類型判斷...")
    
    # 可重試的錯誤
    retryable_errors = [
        socket.timeout(),
        socket.gaierror("DNS resolution failed"),
        ConnectionError("Connection refused"),
        OSError("Network unreachable")
    ]
    
    for error in retryable_errors:
        assert is_retryable_error(error), f"應該可重試但被判斷為不可重試: {error}"
        print(f"  ✅ {type(error).__name__}: 可重試")
    
    # 不可重試的錯誤 (需要模擬HTTPError)
    from urllib.error import HTTPError
    
    # 4xx錯誤不應重試
    http_404 = HTTPError(url="test", code=404, msg="Not Found", hdrs=None, fp=None)
    assert not is_retryable_error(http_404), "404錯誤不應該重試"
    print(f"  ✅ HTTP 404: 不可重試")
    
    # 5xx錯誤應該重試
    http_500 = HTTPError(url="test", code=500, msg="Internal Server Error", hdrs=None, fp=None)
    assert is_retryable_error(http_500), "500錯誤應該重試"
    print(f"  ✅ HTTP 500: 可重試")
    
    print("✅ 錯誤類型判斷測試通過\n")

def test_delay_calculation():
    """測試延遲計算"""
    print("⏱️  測試延遲計算...")
    
    config = RetryConfig(
        initial_delay=1.0,
        backoff_factor=2.0,
        max_delay=10.0,
        jitter=False  # 關閉抖動以便精確測試
    )
    
    expected_delays = [1.0, 2.0, 4.0, 8.0, 10.0, 10.0]  # 最後兩個受max_delay限制
    
    for attempt, expected in enumerate(expected_delays):
        actual = calculate_delay(attempt, config)
        assert actual == expected, f"第{attempt}次延遲應為{expected}，實際為{actual}"
        print(f"  ✅ 第{attempt}次重試延遲: {actual}秒")
    
    print("✅ 延遲計算測試通過\n")

def test_retry_decorator():
    """測試重試裝飾器"""
    print("🔄 測試重試裝飾器...")
    
    # 測試成功情況
    call_count = 0
    
    @retry_on_failure(RetryConfig(max_retries=2, initial_delay=0.1, jitter=False))
    def always_succeed():
        nonlocal call_count
        call_count += 1
        return "success"
    
    result = always_succeed()
    assert result == "success", "成功情況應該返回正確結果"
    assert call_count == 1, "成功情況應該只調用一次"
    print("  ✅ 成功情況測試通過")
    
    # 測試重試後成功
    call_count = 0
    
    @retry_on_failure(RetryConfig(max_retries=3, initial_delay=0.1, jitter=False))
    def succeed_on_third_try():
        nonlocal call_count
        call_count += 1
        if call_count < 3:
            raise socket.timeout("模擬超時")
        return "success after retry"
    
    result = succeed_on_third_try()
    assert result == "success after retry", "重試後成功應該返回正確結果"
    assert call_count == 3, f"應該調用3次，實際調用{call_count}次"
    print("  ✅ 重試後成功測試通過")
    
    # 測試最終失敗
    call_count = 0
    
    @retry_on_failure(RetryConfig(max_retries=2, initial_delay=0.1, jitter=False))
    def always_fail():
        nonlocal call_count
        call_count += 1
        raise socket.timeout("持續超時")
    
    try:
        always_fail()
        assert False, "應該拋出異常"
    except socket.timeout:
        assert call_count == 3, f"應該調用3次（1次初始+2次重試），實際調用{call_count}次"  
        print("  ✅ 最終失敗測試通過")
    
    # 測試不可重試錯誤
    call_count = 0
    
    @retry_on_failure(RetryConfig(max_retries=2, initial_delay=0.1))
    def non_retryable_error():
        nonlocal call_count
        call_count += 1
        from urllib.error import HTTPError
        raise HTTPError(url="test", code=404, msg="Not Found", hdrs=None, fp=None)
    
    try:
        non_retryable_error()
        assert False, "應該拋出NonRetryableError"
    except NonRetryableError:
        assert call_count == 1, "不可重試錯誤應該只調用一次"
        print("  ✅ 不可重試錯誤測試通過")
    
    print("✅ 重試裝飾器測試通過\n")

def test_rss_fetch_integration():
    """測試RSS抓取集成"""
    print("🌐 測試RSS抓取集成...")
    
    # 測試無效URL（應該重試後失敗）
    config = RetryConfig(max_retries=2, initial_delay=0.1, jitter=False)
    
    start_time = time.time()
    result = retry_rss_fetch("http://invalid-domain-that-does-not-exist-12345.com/rss", config)
    elapsed = time.time() - start_time
    
    assert result is None, "無效域名應該返回None"
    assert elapsed > 0.3, f"應該有重試延遲，實際耗時{elapsed:.2f}秒"  # 0.1 + 0.2 = 0.3秒最少延遲
    print(f"  ✅ 無效URL重試測試通過，耗時{elapsed:.2f}秒")
    
    # 測試一個真實但可能不穩定的RSS源
    # 注意：這個測試可能因為網絡條件而失敗，在CI環境中可以跳過
    print("  ⚠️  跳過真實RSS測試（避免網絡依賴）")
    
    print("✅ RSS抓取集成測試通過\n")

def main():
    """運行所有測試"""
    print("🚀 開始重試機制測試...\n")
    
    try:
        test_retryable_error_detection()
        test_delay_calculation()
        test_retry_decorator()
        test_rss_fetch_integration()
        
        print("🎉 所有測試通過！重試機制工作正常。")
        return True
        
    except Exception as e:
        print(f"❌ 測試失敗: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)