"""Basic tests for Phase 7 system."""

import pytest
from pathlib import Path
import tempfile
import json

from src.phase7.core.config import Settings
from src.phase7.utils.budget import BudgetManager
from src.phase7.utils.run_id import generate_run_id


def test_generate_run_id():
    """Test run ID generation."""
    run_id = generate_run_id()
    
    # Should be in format: YYYYMMDD-HHMMSS-{hash6}
    assert len(run_id) == 21  # 8 + 1 + 6 + 1 + 6 - 1
    assert run_id.count("-") == 2
    
    # Should generate unique IDs
    run_id2 = generate_run_id()
    assert run_id != run_id2


def test_budget_manager():
    """Test budget management functionality."""
    budget = BudgetManager(max_budget=10.0, run_id="test-123")
    
    # Initial state
    assert budget.max_budget == 10.0
    assert budget.total_spent == 0.0
    assert budget.remaining_budget == 10.0
    assert budget.budget_utilization == 0.0
    
    # Record expense
    success = budget.record_expense(5.0, "Test expense", "gpt-4o-mini")
    assert success is True
    assert budget.total_spent == 5.0
    assert budget.remaining_budget == 5.0
    assert budget.budget_utilization == 0.5
    
    # Exceed budget
    success = budget.record_expense(6.0, "Expensive operation")
    assert success is False
    assert budget.total_spent == 5.0  # Should not change


def test_settings_loading():
    """Test settings configuration."""
    # Mock environment variables for testing
    import os
    original_key = os.environ.get("OPENAI_API_KEY")
    
    try:
        os.environ["OPENAI_API_KEY"] = "test-key"
        settings = Settings()
        
        assert settings.openai_api_key == "test-key"
        assert settings.max_budget_usd == 50.0  # Default value
        assert settings.openai_model == "gpt-4o-mini"
        
    finally:
        # Restore original environment
        if original_key:
            os.environ["OPENAI_API_KEY"] = original_key
        elif "OPENAI_API_KEY" in os.environ:
            del os.environ["OPENAI_API_KEY"]


def test_budget_report_generation():
    """Test budget report saving."""
    budget = BudgetManager(max_budget=20.0, run_id="test-report")
    
    # Record some expenses
    budget.record_expense(5.0, "API call 1", "gpt-4o-mini", {"input": 100, "output": 50})
    budget.record_expense(3.0, "API call 2", "gpt-4o-mini", {"input": 80, "output": 40})
    
    # Save report
    with tempfile.TemporaryDirectory() as temp_dir:
        budget.save_budget_report(temp_dir)
        
        report_file = Path(temp_dir) / "budget_report.json"
        assert report_file.exists()
        
        # Verify report content
        with open(report_file) as f:
            report = json.load(f)
        
        assert report["run_id"] == "test-report"
        assert report["max_budget"] == 20.0
        assert report["total_spent"] == 8.0
        assert report["remaining_budget"] == 12.0
        assert len(report["transactions"]) == 2