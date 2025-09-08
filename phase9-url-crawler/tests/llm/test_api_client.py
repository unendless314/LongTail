"""
Tests for llm.api_client - payload build, token accounting, error surface
"""

import pytest
import time
from unittest.mock import patch, MagicMock

from src.llm.api_client import LLMClient
from src.config import Config
from src.models import LLMResult
from src.errors import ErrorType


class TestLLMClientConstructor:
    """Test LLMClient constructor and dependency injection"""

    @pytest.mark.unit
    def test_constructor_dependency_injection(self):
        """Test constructor with explicit parameters and Config DI"""
        config = Config({
            'LLM_PROVIDER': 'anthropic',
            'LLM_MODEL': 'claude-3-sonnet', 
            'LLM_TEMPERATURE': '0.5',
            'LLM_MAX_TOKENS': '4000',
            'ANTHROPIC_API_KEY': 'test-key'
        })
        
        # Test explicit parameters override config
        client = LLMClient(
            provider='openai',
            model='gpt-4',
            temperature=0.3,
            max_completion_tokens=2000,
            api_key='explicit-key',
            config=config
        )
        
        assert client.provider == 'openai'  # explicit override
        assert client.model == 'gpt-4'  # explicit override
        assert client.temperature == 0.3  # explicit override
        assert client.max_completion_tokens == 2000  # explicit override
        assert client.api_key == 'explicit-key'  # explicit override

    @pytest.mark.unit
    def test_config_fallback_values(self):
        """Test falling back to config values when parameters are None"""
        config = Config({
            'LLM_PROVIDER': 'anthropic',
            'LLM_MODEL': 'claude-3-sonnet',
            'LLM_TEMPERATURE': '0.7',
            'LLM_MAX_TOKENS': '8000',
            'ANTHROPIC_API_KEY': 'config-key'
        })
        
        client = LLMClient(config=config)
        
        assert client.provider == 'anthropic'
        assert client.model == 'claude-3-sonnet'
        assert client.temperature == 0.7
        assert client.max_completion_tokens == 8000
        assert client.api_key == 'config-key'

    @pytest.mark.unit
    def test_config_validation_missing_api_key(self):
        """Test CONFIG_ERROR for missing API key"""
        config = Config({
            'LLM_PROVIDER': 'openai',
            'LLM_MODEL': 'gpt-3.5-turbo'
            # Missing OPENAI_API_KEY
        })
        
        with pytest.raises(Exception) as exc_info:
            LLMClient(config=config)
        
        assert hasattr(exc_info.value, 'error_type')
        assert exc_info.value.error_type == ErrorType.CONFIG_ERROR

    @pytest.mark.unit
    def test_config_validation_invalid_temperature(self):
        """Test VALIDATION_ERROR for invalid temperature"""
        config = Config({
            'LLM_PROVIDER': 'openai',
            'OPENAI_API_KEY': 'test-key',
            'LLM_TEMPERATURE': '3.0'  # Invalid: must be 0-2
        })
        
        with pytest.raises(Exception) as exc_info:
            LLMClient(config=config)
            
        assert hasattr(exc_info.value, 'error_type')
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR

    @pytest.mark.unit
    def test_config_validation_invalid_max_tokens(self):
        """Test VALIDATION_ERROR for invalid max_completion_tokens"""
        with pytest.raises(Exception) as exc_info:
            LLMClient(
                provider='openai',
                api_key='test-key',
                max_completion_tokens=-100  # Invalid: must be positive
            )
        
        assert hasattr(exc_info.value, 'error_type')
        assert exc_info.value.error_type == ErrorType.VALIDATION_ERROR


class TestLLMClientTransportStub:
    """Test transport stub dependency injection for testing"""

    @pytest.mark.unit
    def test_transport_stub_success(self):
        """Test call_API with transport stub returns success"""
        def mock_transport(content, prompt):
            return f"Processed: {content[:20]}..."
        
        client = LLMClient(
            provider='openai',
            api_key='test-key',
            transport=mock_transport
        )
        
        result = client.call_API("Test content", "Test prompt")
        
        assert isinstance(result, LLMResult)
        assert result.status == 'success'
        assert result.processed_content == "Processed: Test content..."
        assert result.error is None

    @pytest.mark.unit
    def test_transport_stub_with_config(self):
        """Test transport stub with Config injection"""
        config = Config({
            'LLM_PROVIDER': 'openai',
            'OPENAI_API_KEY': 'test-key',
            'MAX_CONTENT_LENGTH': '50'
        })
        
        def mock_transport(content, prompt):
            return "Mock response"
            
        client = LLMClient(config=config, transport=mock_transport)
        result = client.call_API("Short content", "Test prompt")
        
        assert result.status == 'success'
        assert result.processed_content == "Mock response"


class TestLLMClientErrorHandling:
    """Test error mapping and handling"""

    @pytest.mark.unit
    def test_content_too_large_error(self):
        """Test CONTENT_TOO_LARGE error for oversized content"""
        config = Config({
            'LLM_PROVIDER': 'openai',
            'OPENAI_API_KEY': 'test-key',
            'MAX_CONTENT_LENGTH': '10'  # Very small limit
        })
        
        client = LLMClient(config=config)
        result = client.call_API("This is definitely longer than 10 characters", "prompt")
        
        assert result.status == 'failed'
        assert result.error == ErrorType.CONTENT_TOO_LARGE.value
        assert result.processed_content == ""

    @pytest.mark.unit  
    def test_error_mapping_api_invalid_request(self):
        """Test mapping of 400/401/403 to API_INVALID_REQUEST"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        # Test 400 error
        class MockError400(Exception):
            status_code = 400
        
        error_type = client._map_exception_to_error_type(MockError400())
        assert error_type == ErrorType.API_INVALID_REQUEST

        # Test 401 error  
        class MockError401(Exception):
            status_code = 401
            
        error_type = client._map_exception_to_error_type(MockError401())
        assert error_type == ErrorType.API_INVALID_REQUEST

    @pytest.mark.unit
    def test_error_mapping_api_rate_limit(self):
        """Test mapping of 429 to API_RATE_LIMIT"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        class MockError429(Exception):
            status_code = 429
            
        error_type = client._map_exception_to_error_type(MockError429())
        assert error_type == ErrorType.API_RATE_LIMIT

    @pytest.mark.unit
    def test_error_mapping_api_error(self):
        """Test mapping of 5xx to API_ERROR"""  
        client = LLMClient(provider='openai', api_key='test-key')
        
        class MockError500(Exception):
            status_code = 500
            
        error_type = client._map_exception_to_error_type(MockError500())
        assert error_type == ErrorType.API_ERROR

    @pytest.mark.unit
    def test_error_mapping_network_error(self):
        """Test mapping of connection errors to NETWORK_ERROR"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        class MockConnectionError(Exception):
            pass
        MockConnectionError.__name__ = 'ConnectionError'
        
        error_type = client._map_exception_to_error_type(MockConnectionError())
        assert error_type == ErrorType.NETWORK_ERROR


class TestLLMClientRetryMechanism:
    """Test 429 retry mechanism with exponential backoff"""

    @pytest.mark.unit
    @patch('time.sleep')
    def test_429_retry_success_on_second_attempt(self, mock_sleep):
        """Test successful retry after 429 error"""
        
        client = LLMClient(provider='openai', api_key='test-key')
        
        call_count = 0
        def mock_openai_with_retry(*args):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                # First call: 429 error
                error = Exception("Rate limit exceeded")
                error.status_code = 429
                raise error
            else:
                # Second call: success
                return "Success after retry"
        
        with patch.object(client, '_call_openai', side_effect=mock_openai_with_retry):
            result = client._call_impl([{"role": "user", "content": "test"}], 1000, 0.7)
            
            assert result == "Success after retry"
            assert mock_sleep.called  # Verify sleep was called for backoff
            assert call_count == 2

    @pytest.mark.unit
    @patch('time.sleep')
    def test_429_retry_exhaustion(self, mock_sleep):
        """Test retry exhaustion after max attempts"""
        
        def always_429(*args):
            error = Exception("Persistent rate limit")
            error.status_code = 429
            raise error
        
        client = LLMClient(provider='openai', api_key='test-key')
        
        with patch.object(client, '_call_openai', side_effect=always_429):
            with pytest.raises(Exception) as exc_info:
                client._call_impl([{"role": "user", "content": "test"}], 1000, 0.7)
            
            # Should have tried 3 times (max_retries=3)
            assert mock_sleep.call_count == 2  # 2 sleep calls for 3 attempts
            assert "rate limit" in str(exc_info.value).lower()

    @pytest.mark.unit
    @patch('time.sleep')
    def test_non_retryable_error_immediate_failure(self, mock_sleep):
        """Test non-retryable errors fail immediately"""
        
        def non_retryable_error(*args):
            error = Exception("Invalid API key")
            error.status_code = 401  # Should not retry
            raise error
        
        client = LLMClient(provider='openai', api_key='test-key')
        
        with patch.object(client, '_call_openai', side_effect=non_retryable_error):
            with pytest.raises(Exception) as exc_info:
                client._call_impl([{"role": "user", "content": "test"}], 1000, 0.7)
            
            # Should not have slept (no retry)
            assert not mock_sleep.called
            assert "Invalid API key" in str(exc_info.value)


class TestLLMClientTokenCalculation:
    """Test deterministic token calculation"""

    @pytest.mark.unit
    def test_token_calculation_basic(self):
        """Test basic token calculation for different content types"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        # Test cases: (text, expected_prompt_tokens)
        test_cases = [
            ("", 1),  # Empty string minimum
            ("hello world", 2),  # 2 English words
            ("你好世界", 6),  # 4 Chinese chars * 1.5 = 6
            ("hello 你好!", 4),  # 1 word + 2 chars*1.5 + 1 punct*0.25 = 4.25 -> 4
            ("!@#$%", 1),  # 5 punct * 0.25 = 1.25 -> 1 (minimum 1)
        ]
        
        for text, expected in test_cases:
            result = client.get_token_usage(text)
            assert result['prompt_tokens'] == expected, f"Failed for text: '{text}'"
            assert result['completion_tokens'] == 0
            assert result['total_tokens'] == expected

    @pytest.mark.unit
    def test_token_calculation_with_completion(self):
        """Test token calculation with both prompt and completion"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        result = client.get_token_usage("hello", "world")
        
        assert result['prompt_tokens'] == 1  # "hello"
        assert result['completion_tokens'] == 1  # "world"  
        assert result['total_tokens'] == 2

    @pytest.mark.unit
    def test_token_calculation_edge_cases(self):
        """Test token calculation edge cases"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        # Mixed content with numbers and symbols
        result = client.get_token_usage("Price: $100.50 (美元)")
        # Actual calculation:
        # "Price" (1 word) + ":$100.50(" + ")" (5 punct * 0.25 = 1.25 -> 1) + "美元" (2 chinese * 1.5 = 3)
        # Total: 1 + 1 + 3 = 5
        expected = 5
        assert result['prompt_tokens'] == expected

    @pytest.mark.unit  
    def test_helper_methods(self):
        """Test individual token counting helper methods"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        # Test Chinese character counting
        assert client._count_chinese_chars("你好世界") == 4
        assert client._count_chinese_chars("hello 你好 world") == 2
        assert client._count_chinese_chars("hello world") == 0
        
        # Test English word counting  
        assert client._count_english_words("hello world test") == 3
        assert client._count_english_words("你好世界") == 0
        assert client._count_english_words("hello 你好 world") == 2
        
        # Test punctuation counting
        assert client._count_punctuation("hello!") == 1
        assert client._count_punctuation("!@#$%") == 5
        assert client._count_punctuation("hello world") == 0


class TestLLMClientProviderFactory:
    """Test provider factory and adapter methods"""

    @pytest.mark.unit
    def test_provider_factory_openai(self):
        """Test OpenAI provider factory"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        # Test that unsupported provider raises ValueError
        client.provider = 'unsupported'
        with pytest.raises(ValueError, match="Unsupported provider"):
            client._call_impl([{"role": "user", "content": "test"}], 1000, 0.7)

    @pytest.mark.unit
    def test_message_building(self):
        """Test centralized message building"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        messages = client._build_messages("user content", "system prompt")
        
        expected = [
            {"role": "system", "content": "system prompt"},
            {"role": "user", "content": "user content"}
        ]
        assert messages == expected

    @pytest.mark.unit
    def test_delayed_import_openai(self):
        """Test delayed import of OpenAI library"""
        # Test that client is initially None
        client = LLMClient(provider='openai', api_key='test-key')
        assert client._client is None
        
        # Test that _create_client works (we'll mock the import inside the method)
        with patch('builtins.__import__') as mock_import:
            mock_openai = MagicMock()
            mock_client = MagicMock()
            mock_openai.OpenAI.return_value = mock_client
            
            def side_effect(name, *args, **kwargs):
                if name == 'openai':
                    return mock_openai
                else:
                    return __import__(name, *args, **kwargs)
            
            mock_import.side_effect = side_effect
            
            # Mock the module-level import that happens inside _create_client
            with patch.dict('sys.modules', {'openai': mock_openai}):
                created_client = client._create_client()
                assert created_client == mock_client

    @pytest.mark.unit
    def test_import_error_handling(self):
        """Test handling of missing library imports"""
        client = LLMClient(provider='openai', api_key='test-key')
        
        # Mock the import statement inside _create_client to raise ImportError
        with patch('builtins.__import__', side_effect=ImportError("No module named 'openai'")):
            with pytest.raises(ValueError, match="library not available"):
                client._create_client()