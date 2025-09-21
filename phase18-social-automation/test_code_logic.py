#!/usr/bin/env python3
"""
Phase 18 ChatGPT 代碼邏輯測試 (不需要 API Key)
驗證修復後的代碼結構和方法是否正確
"""

import sys
from pathlib import Path
from unittest.mock import Mock, AsyncMock

# 添加根目錄到 Python 路徑
sys.path.insert(0, str(Path(__file__).parent))

from src.clients.chatgpt_client import ChatGPTClient
from src.data_models import APIResponse, TokenUsage


def test_client_initialization():
    """測試客戶端初始化邏輯"""
    print("🔧 測試客戶端初始化...")

    # 模擬環境變數
    import os
    os.environ['OPENAI_API_KEY'] = 'test-key-for-testing'

    try:
        config = {
            'model': 'gpt-5-mini',
            'timeout': 120,
            'max_retries': 3,
            'web_search_enabled': True
        }

        client = ChatGPTClient(config)

        # 檢查關鍵屬性
        assert client.model_name == 'gpt-5-mini'
        assert client.timeout == 120
        assert client.max_retries == 3
        assert client.web_search_enabled == True

        print("✅ 客戶端初始化測試通過")
        return True

    except Exception as e:
        print(f"❌ 客戶端初始化測試失敗: {e}")
        return False


def test_extract_content_responses_api():
    """測試 Responses API 格式的內容提取"""
    print("🔧 測試 Responses API 內容提取...")

    try:
        # 模擬 Responses API 回應結構
        mock_response = Mock()
        mock_response.output = [
            Mock(
                type='message',
                content=[
                    Mock(
                        type='output_text',
                        text='這是來自 web search 的測試內容，包含最新的比特幣價格和市場動態資訊。'
                    )
                ]
            )
        ]

        # 創建客戶端實例
        import os
        os.environ['OPENAI_API_KEY'] = 'test-key-for-testing'

        config = {'model': 'gpt-5-mini', 'web_search_enabled': True}
        client = ChatGPTClient(config)

        # 測試內容提取
        content = client._extract_content(mock_response)

        expected_content = '這是來自 web search 的測試內容，包含最新的比特幣價格和市場動態資訊。'
        assert content == expected_content, f"Expected: {expected_content}, Got: {content}"

        print("✅ Responses API 內容提取測試通過")
        return True

    except Exception as e:
        print(f"❌ Responses API 內容提取測試失敗: {e}")
        return False


def test_extract_content_fallback():
    """測試向後兼容的內容提取 (Chat Completions 格式)"""
    print("🔧 測試向後兼容內容提取...")

    try:
        # 模擬 Chat Completions API 回應結構
        mock_response = Mock()
        mock_response.output = None  # 沒有 output 屬性
        mock_response.choices = [
            Mock(
                message=Mock(
                    content='這是來自 Chat Completions API 的測試內容。'
                )
            )
        ]

        # 創建客戶端實例
        import os
        os.environ['OPENAI_API_KEY'] = 'test-key-for-testing'

        config = {'model': 'gpt-5-mini', 'web_search_enabled': True}
        client = ChatGPTClient(config)

        # 測試內容提取
        content = client._extract_content(mock_response)

        expected_content = '這是來自 Chat Completions API 的測試內容。'
        assert content == expected_content, f"Expected: {expected_content}, Got: {content}"

        print("✅ 向後兼容內容提取測試通過")
        return True

    except Exception as e:
        print(f"❌ 向後兼容內容提取測試失敗: {e}")
        return False


def test_token_usage_extraction():
    """測試 token 使用統計提取"""
    print("🔧 測試 token 使用統計提取...")

    try:
        # 模擬回應結構
        mock_response = Mock()
        mock_response.usage = Mock(
            prompt_tokens=100,
            completion_tokens=150,
            total_tokens=250
        )

        # 創建客戶端實例
        import os
        os.environ['OPENAI_API_KEY'] = 'test-key-for-testing'

        config = {'model': 'gpt-5-mini', 'web_search_enabled': True}
        client = ChatGPTClient(config)

        # 測試 token 提取
        token_usage = client._extract_token_usage(mock_response)

        assert token_usage.input_tokens == 100
        assert token_usage.output_tokens == 150
        assert token_usage.total_tokens == 250

        print("✅ Token 使用統計提取測試通過")
        return True

    except Exception as e:
        print(f"❌ Token 使用統計提取測試失敗: {e}")
        return False


def test_client_info():
    """測試客戶端資訊取得"""
    print("🔧 測試客戶端資訊取得...")

    try:
        import os
        os.environ['OPENAI_API_KEY'] = 'test-key-for-testing'

        config = {
            'model': 'gpt-5-mini',
            'timeout': 120,
            'max_retries': 3,
            'web_search_enabled': True
        }
        client = ChatGPTClient(config)

        info = client.get_client_info()

        assert info['provider'] == 'chatgpt'
        assert info['model'] == 'gpt-5-mini'
        assert info['web_search_enabled'] == True
        assert info['api_key_set'] == True

        print("✅ 客戶端資訊取得測試通過")
        return True

    except Exception as e:
        print(f"❌ 客戶端資訊取得測試失敗: {e}")
        return False


def main():
    """運行所有測試"""
    print("🚀 Phase 18 ChatGPT 代碼邏輯測試")
    print("=" * 60)

    tests = [
        test_client_initialization,
        test_extract_content_responses_api,
        test_extract_content_fallback,
        test_token_usage_extraction,
        test_client_info
    ]

    passed = 0
    total = len(tests)

    for test in tests:
        try:
            if test():
                passed += 1
            print()
        except Exception as e:
            print(f"❌ 測試執行失敗: {e}\n")

    print("=" * 60)
    print(f"📊 測試結果: {passed}/{total} 通過")

    if passed == total:
        print("🎉 所有代碼邏輯測試通過! ChatGPT 連網功能修復成功")
        print("📝 備註: 需要真實 API Key 才能測試實際的網路搜尋功能")
    else:
        print("❌ 部分測試失敗，請檢查代碼")

    print("=" * 60)


if __name__ == "__main__":
    main()