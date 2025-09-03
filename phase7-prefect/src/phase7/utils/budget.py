"""Budget management for AI API costs."""

from datetime import datetime
from typing import Dict, Any
from pathlib import Path
import json


class BudgetManager:
    """Track and control AI API spending."""
    
    def __init__(self, max_budget: float, run_id: str):
        self.max_budget = max_budget
        self.run_id = run_id
        self.total_spent = 0.0
        self.transactions = []
    
    @property
    def remaining_budget(self) -> float:
        """Get remaining budget."""
        return max(0, self.max_budget - self.total_spent)
    
    @property
    def budget_utilization(self) -> float:
        """Get budget utilization percentage."""
        if self.max_budget == 0:
            return 0.0
        return self.total_spent / self.max_budget
    
    def can_spend(self, amount: float) -> bool:
        """Check if we can spend the given amount."""
        return self.total_spent + amount <= self.max_budget
    
    def record_expense(
        self, 
        amount: float, 
        description: str, 
        model: str = None,
        tokens_used: Dict[str, int] = None
    ) -> bool:
        """
        Record an expense transaction.
        
        Args:
            amount: Cost in USD
            description: Description of the expense
            model: AI model used
            tokens_used: Token usage details
            
        Returns:
            True if expense was recorded, False if budget exceeded
        """
        if not self.can_spend(amount):
            return False
        
        transaction = {
            "timestamp": datetime.utcnow().isoformat(),
            "amount": amount,
            "description": description,
            "model": model,
            "tokens_used": tokens_used or {},
            "cumulative_spent": self.total_spent + amount
        }
        
        self.transactions.append(transaction)
        self.total_spent += amount
        
        return True
    
    def save_budget_report(self, output_dir: str) -> None:
        """Save budget report to file."""
        report = {
            "run_id": self.run_id,
            "max_budget": self.max_budget,
            "total_spent": self.total_spent,
            "remaining_budget": self.remaining_budget,
            "utilization_pct": self.budget_utilization * 100,
            "transactions": self.transactions,
            "generated_at": datetime.utcnow().isoformat()
        }
        
        output_path = Path(output_dir) / "budget_report.json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)