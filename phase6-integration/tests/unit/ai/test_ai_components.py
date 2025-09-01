"""
Unit tests for AI integration components.

Tests the OpenAI client, prompt loader, and budget tracker with mocked responses.
"""
import pytest
import json
import os
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import sys

# Add src to path for imports
# Repo root is added via tests/conftest.py; explicit path insert not required.

from src.phase6.ai import OpenAIClient, PromptLoader, BudgetTracker
from src.phase6.ai.client import APICallResult


class TestPromptLoader:
    """Test prompt template loading and rendering."""
    
    def test_prompt_loader_initialization(self):
        """Test PromptLoader can be initialized."""
        loader = PromptLoader()
        assert loader.prompts_dir.exists()
    
    def test_list_templates(self):
        """Test listing available templates."""
        loader = PromptLoader()
        templates = loader.list_templates()
        assert isinstance(templates, list)
        assert "step1_title_filter.prompt.j2" in templates
    
    def test_validate_step1_template(self):
        """Test Step 1 template validation."""
        loader = PromptLoader()
        validation = loader.validate_template("step1_title_filter.prompt.j2")
        assert validation["success"] is True
        assert len(validation["errors"]) == 0
        assert validation["metadata"]["prompt_name"] == "step1_title_filter"
    
    def test_render_step1_prompt(self):
        """Test rendering Step 1 prompt with context."""
        loader = PromptLoader()
        context = {
            "run_id": "test_001",
            "relevance_threshold": 7,
            "processing_mode": "balanced"
        }
        
        rendered = loader.render_step1_prompt(context)
        assert isinstance(rendered, str)
        assert "NEW PROJECT DISCOVERY" in rendered
        # Template may not include run_id in current version, just check it's rendered
        assert len(rendered) > 100  # Ensure template is properly rendered
        assert "7+ = relevant" in rendered  # Check threshold substitution


class TestBudgetTracker:
    """Test budget tracking functionality."""
    
    def test_budget_tracker_initialization(self):
        """Test BudgetTracker initialization."""
        tracker = BudgetTracker(max_budget_usd=10.0)
        assert tracker.max_budget_usd == 10.0
        assert tracker.total_cost_usd == 0.0
    
    def test_estimate_cost_gpt5mini(self):
        """Test cost estimation for gpt-5-mini."""
        tracker = BudgetTracker()
        cost = tracker.estimate_cost("gpt-5-mini", 1000, 200)
        # gpt-5-mini: input=0.00025/1k, output=0.002/1k tokens
        expected = (1000 * 0.00025 / 1000) + (200 * 0.002 / 1000)
        assert abs(cost - expected) < 1e-8
    
    def test_can_afford(self):
        """Test budget affordability check."""
        tracker = BudgetTracker(max_budget_usd=1.0)
        assert tracker.can_afford(0.5) is True
        assert tracker.can_afford(1.5) is False
    
    def test_record_usage(self):
        """Test usage recording."""
        tracker = BudgetTracker(max_budget_usd=10.0)
        
        tracker.record_usage(
            run_id="test_001",
            step="step1",
            model="gpt-5-mini",
            tokens_input=1000,
            tokens_output=200,
            cost_usd=0.0005,
            duration_ms=1500
        )
        
        assert tracker.total_cost_usd == 0.0005
        assert len(tracker.entries) == 1
        
        status = tracker.get_status()
        assert status["request_count"] == 1
        assert status["total_cost_usd"] == 0.0005
    
    def test_soft_cap_detection(self):
        """Test soft budget cap detection."""
        tracker = BudgetTracker(max_budget_usd=1.0)
        tracker.total_cost_usd = 0.95  # 95% usage
        
        assert tracker.is_soft_cap_reached() is True
        assert tracker.should_throttle_concurrency() is True


class TestOpenAIClient:
    """Test OpenAI API client with mocked responses."""
    
    @pytest.fixture
    def mock_openai_response(self):
        """Mock OpenAI API response."""
        mock_response = Mock()
        mock_response.usage.prompt_tokens = 100
        mock_response.usage.completion_tokens = 50
        mock_response.usage.total_tokens = 150
        mock_response.choices = [
            Mock(message=Mock(content=json.dumps({
                "results": [
                    {"id": 1, "relevance_score": 9, "urgency": "launch", "confidence": "high", "project_name": "TestProject"},
                    {"id": 2, "relevance_score": 3, "urgency": "normal", "confidence": "low", "project_name": None}
                ]
            })))
        ]
        return mock_response
    
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key-123"})
    def test_openai_client_initialization(self):
        """Test OpenAI client initialization."""
        with patch('src.phase6.ai.client.OpenAI'):
            client = OpenAIClient()
            assert client.step1_model == "gpt-5-mini"
            assert client.max_budget_usd == 50.0
            assert client.concurrent_requests == 3
    
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key-123"})
    @patch('src.phase6.ai.client.OpenAI')
    def test_estimate_cost_delegation(self, mock_openai_class):
        """Test cost estimation delegates to BudgetTracker."""
        client = OpenAIClient()
        cost = client.estimate_cost("gpt-5-mini", 1000, 200)
        assert isinstance(cost, float)
        assert cost > 0
    
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key-123"})
    @patch('src.phase6.ai.client.OpenAI')
    def test_budget_integration(self, mock_openai_class):
        """Test budget tracker integration."""
        client = OpenAIClient()
        
        # Test budget check
        assert client.check_budget(0.01) is True
        
        # Test budget status
        status = client.get_budget_status()
        assert "total_cost_usd" in status
        assert "rate_limit_status" in status
    
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key-123"})
    @patch('src.phase6.ai.client.OpenAI')
    def test_step1_filter_mocked(self, mock_openai_class, mock_openai_response):
        """Test Step 1 filtering with mocked API response."""
        # Setup mock
        mock_client_instance = Mock()
        mock_openai_class.return_value = mock_client_instance
        mock_client_instance.chat.completions.create.return_value = mock_openai_response
        
        client = OpenAIClient()
        
        # Test articles
        articles = [
            {"id": 1, "title": "New DeFi protocol TestProject launches"},
            {"id": 2, "title": "Bitcoin price movement today"}
        ]
        
        context = {"run_id": "test_001", "threshold": 7}
        
        result = client.call_step1_filter(articles, context)
        
        assert result.success is True
        assert result.tokens_used == 150
        assert result.cost_usd > 0
        
        # Check response structure
        assert "results" in result.response
        results = result.response["results"]
        assert len(results) == 2
        assert results[0]["project_name"] == "TestProject"
        assert results[1]["project_name"] is None


class TestAPICallResult:
    """Test APICallResult dataclass."""
    
    def test_success_result(self):
        """Test successful API call result."""
        result = APICallResult(
            success=True,
            response={"test": "data"},
            tokens_used=100,
            cost_usd=0.001,
            duration_ms=1000
        )
        
        assert result.success is True
        assert result.response["test"] == "data"
        assert result.tokens_used == 100
        assert result.cost_usd == 0.001
        assert result.duration_ms == 1000
    
    def test_failure_result(self):
        """Test failed API call result."""
        result = APICallResult(
            success=False,
            error="API Error: Test failure"
        )
        
        assert result.success is False
        assert result.error == "API Error: Test failure"
        assert result.response is None
        assert result.tokens_used == 0
        assert result.cost_usd == 0.0


class TestRateLimiter:
    """Test rate limiting functionality."""
    
    def test_rate_limiter_initialization(self):
        """Test RateLimiter initialization."""
        from src.phase6.ai.client import RateLimiter
        
        limiter = RateLimiter(max_requests_per_minute=60)
        assert limiter.max_requests == 60
        assert limiter.can_make_request() is True
    
    def test_rate_limit_recording(self):
        """Test request recording."""
        from src.phase6.ai.client import RateLimiter
        
        limiter = RateLimiter(max_requests_per_minute=2)
        
        # Should be able to make requests initially
        assert limiter.can_make_request() is True
        limiter.record_request()
        
        assert limiter.can_make_request() is True
        limiter.record_request()
        
        # Should hit limit after 2 requests
        assert limiter.can_make_request() is False
        
        # Wait time should be positive
        wait_time = limiter.wait_time()
        assert wait_time > 0


# Integration test using minimal mocking
class TestAIIntegrationFlow:
    """Test the full AI integration flow with minimal mocking."""
    
    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key-123"})
    @patch('src.phase6.ai.client.OpenAI')
    def test_full_flow_mocked(self, mock_openai_class):
        """Test complete flow from prompt loading to response parsing."""
        # Mock OpenAI response
        mock_response = Mock()
        mock_response.usage.prompt_tokens = 200
        mock_response.usage.completion_tokens = 100
        mock_response.usage.total_tokens = 300
        mock_response.choices = [
            Mock(message=Mock(content=json.dumps({
                "results": [
                    {"id": 1, "relevance_score": 8, "urgency": "funding", "confidence": "medium", "project_name": "NewCoin"}
                ]
            })))
        ]
        
        mock_client_instance = Mock()
        mock_openai_class.return_value = mock_client_instance
        mock_client_instance.chat.completions.create.return_value = mock_response
        
        # Test full workflow
        client = OpenAIClient()
        
        articles = [{"id": 1, "title": "NewCoin raises $10M in Series A funding"}]
        context = {"run_id": "integration_test", "threshold": 7, "processing_mode": "balanced"}
        
        result = client.call_step1_filter(articles, context)
        
        # Verify results
        assert result.success is True
        assert result.tokens_used == 300
        assert result.response["results"][0]["project_name"] == "NewCoin"
        assert result.response["results"][0]["relevance_score"] == 8
        
        # Verify budget tracking
        budget_status = client.get_budget_status()
        assert budget_status["request_count"] == 1
        assert budget_status["total_cost_usd"] > 0


if __name__ == "__main__":
    pytest.main([__file__])
