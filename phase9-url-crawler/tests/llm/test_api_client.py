"""
Tests for llm.api_client - payload build, token accounting, error surface
"""

import pytest


class TestLLMClient:
    """Test cases for LLMClient"""
    
    @pytest.mark.unit
    def test_call_api_success(self):
        """Test call_API returns LLMResult with status='success'"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_call_api_failure(self):
        """Test call_API returns LLMResult with status='failed' on API error"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_call_api_error_propagation(self):
        """Test call_API properly propagates and maps API errors"""
        pytest.fail("待實作（重要功能）")
    
    @pytest.mark.unit
    def test_get_token_usage_basic(self):
        """Test get_token_usage calculates tokens for basic text"""
        pytest.fail("待實作（重要功能）")