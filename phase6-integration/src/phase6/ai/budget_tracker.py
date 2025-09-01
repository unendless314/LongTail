"""
Budget Tracker

Tracks API costs and enforces budget limits.
"""
import json
import os
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)


@dataclass
class BudgetEntry:
    """Single budget tracking entry."""
    timestamp: str
    run_id: str
    step: str
    model: str
    tokens_input: int
    tokens_output: int
    tokens_total: int
    cost_usd: float
    request_duration_ms: int


class BudgetTracker:
    """
    Tracks AI API costs and enforces budget limits.
    """
    
    def __init__(self, max_budget_usd: Optional[float] = None):
        """
        Initialize budget tracker.
        
        Args:
            max_budget_usd: Maximum budget in USD. Defaults to MAX_BUDGET_USD env var.
        """
        self.max_budget_usd = max_budget_usd or float(os.getenv("MAX_BUDGET_USD", "50.0"))
        self.soft_cap_pct = float(os.getenv("BUDGET_SOFT_CAP_PCT", "0.90"))
        self.concurrency_throttle_pct = float(os.getenv("BUDGET_CONCURRENCY_THROTTLE_PCT", "0.85"))
        
        self.total_cost_usd = 0.0
        self.entries = []
        
        # Load pricing configuration
        self.pricing = self._load_pricing_config()
        
        logger.info(f"BudgetTracker initialized. Max budget: ${self.max_budget_usd}")
    
    def _load_pricing_config(self) -> Dict[str, Dict[str, float]]:
        """Load pricing configuration from file or use defaults."""
        pricing_path = os.getenv("PRICE_CONFIG_PATH", "config/pricing/openai.json")
        
        # Default pricing (per token)
        default_pricing = {
            "gpt-5-mini": {"input": 0.00025 / 1000, "output": 0.002 / 1000},
            "gpt-4o-mini": {"input": 0.00015 / 1000, "output": 0.0006 / 1000},
            "gpt-4o": {"input": 0.005 / 1000, "output": 0.015 / 1000},
            "gpt-4": {"input": 0.03 / 1000, "output": 0.06 / 1000}
        }
        
        try:
            pricing_file = Path(pricing_path)
            if pricing_file.exists():
                with open(pricing_file, 'r') as f:
                    config = json.load(f)
                
                # Convert per-1000-token pricing to per-token
                pricing = {}
                for model, rates in config.items():
                    if isinstance(rates, dict) and "input" in rates and "output" in rates:
                        pricing[model] = {
                            "input": rates["input"] / 1000,
                            "output": rates["output"] / 1000
                        }
                
                logger.info(f"Loaded pricing config from {pricing_path}")
                return pricing
        except Exception as e:
            logger.warning(f"Failed to load pricing config from {pricing_path}: {str(e)}")
        
        logger.info("Using default pricing configuration")
        return default_pricing
    
    def estimate_cost(self, model: str, input_tokens: int, output_tokens: int = 100) -> float:
        """
        Estimate cost for a request.
        
        Args:
            model: OpenAI model name
            input_tokens: Number of input tokens
            output_tokens: Expected number of output tokens
            
        Returns:
            Estimated cost in USD
        """
        if model not in self.pricing:
            logger.warning(f"Unknown model {model}, using gpt-4o-mini pricing")
            model = "gpt-4o-mini"
        
        pricing = self.pricing[model]
        cost = (input_tokens * pricing["input"]) + (output_tokens * pricing["output"])
        
        return cost
    
    def can_afford(self, estimated_cost: float) -> bool:
        """
        Check if estimated cost is within budget.
        
        Args:
            estimated_cost: Estimated cost in USD
            
        Returns:
            True if request is affordable
        """
        return (self.total_cost_usd + estimated_cost) <= self.max_budget_usd
    
    def should_throttle_concurrency(self) -> bool:
        """
        Check if concurrency should be throttled due to budget usage.
        
        Returns:
            True if concurrency should be reduced
        """
        usage_pct = (self.total_cost_usd / self.max_budget_usd)
        return usage_pct >= self.concurrency_throttle_pct
    
    def is_soft_cap_reached(self) -> bool:
        """
        Check if soft budget cap is reached.
        
        Returns:
            True if soft cap is reached
        """
        usage_pct = (self.total_cost_usd / self.max_budget_usd)
        return usage_pct >= self.soft_cap_pct
    
    def record_usage(self, run_id: str, step: str, model: str,
                    tokens_input: int, tokens_output: int, 
                    cost_usd: float, duration_ms: int) -> None:
        """
        Record API usage.
        
        Args:
            run_id: Run identifier
            step: Processing step (step1, step3)
            model: OpenAI model used
            tokens_input: Input tokens used
            tokens_output: Output tokens generated
            cost_usd: Actual cost in USD
            duration_ms: Request duration in milliseconds
        """
        entry = BudgetEntry(
            timestamp=datetime.now(timezone.utc).isoformat(),
            run_id=run_id,
            step=step,
            model=model,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
            tokens_total=tokens_input + tokens_output,
            cost_usd=cost_usd,
            request_duration_ms=duration_ms
        )
        
        self.entries.append(entry)
        self.total_cost_usd += cost_usd
        
        logger.info(f"Recorded usage: {step} ${cost_usd:.4f} ({tokens_input + tokens_output} tokens)")
        
        # Log warnings if approaching limits
        usage_pct = (self.total_cost_usd / self.max_budget_usd) * 100
        
        if usage_pct >= 90:
            logger.warning(f"Budget usage: {usage_pct:.1f}% (${self.total_cost_usd:.2f}/${self.max_budget_usd})")
        elif usage_pct >= self.concurrency_throttle_pct * 100:
            logger.info(f"Budget usage: {usage_pct:.1f}%, concurrency throttling active")
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current budget status.
        
        Returns:
            Dictionary with budget status information
        """
        usage_pct = (self.total_cost_usd / self.max_budget_usd) * 100 if self.max_budget_usd > 0 else 0
        
        return {
            "total_cost_usd": round(self.total_cost_usd, 6),
            "max_budget_usd": self.max_budget_usd,
            "remaining_usd": round(self.max_budget_usd - self.total_cost_usd, 6),
            "usage_pct": round(usage_pct, 2),
            "request_count": len(self.entries),
            "soft_cap_reached": self.is_soft_cap_reached(),
            "should_throttle": self.should_throttle_concurrency(),
            "total_tokens": sum(entry.tokens_total for entry in self.entries),
            "avg_cost_per_request": round(self.total_cost_usd / len(self.entries), 6) if self.entries else 0,
        }
    
    def get_usage_by_step(self) -> Dict[str, Dict[str, Any]]:
        """
        Get usage statistics grouped by step.
        
        Returns:
            Dictionary with usage stats per step
        """
        step_stats = {}
        
        for entry in self.entries:
            if entry.step not in step_stats:
                step_stats[entry.step] = {
                    "request_count": 0,
                    "total_cost_usd": 0.0,
                    "total_tokens": 0,
                    "avg_duration_ms": 0
                }
            
            stats = step_stats[entry.step]
            stats["request_count"] += 1
            stats["total_cost_usd"] += entry.cost_usd
            stats["total_tokens"] += entry.tokens_total
            stats["avg_duration_ms"] = (
                (stats["avg_duration_ms"] * (stats["request_count"] - 1) + entry.request_duration_ms)
                / stats["request_count"]
            )
        
        # Round values
        for step_name, stats in step_stats.items():
            stats["total_cost_usd"] = round(stats["total_cost_usd"], 6)
            stats["avg_duration_ms"] = round(stats["avg_duration_ms"], 1)
        
        return step_stats
    
    def export_usage_log(self, output_path: Optional[str] = None) -> str:
        """
        Export usage log to JSON file.
        
        Args:
            output_path: Output file path. If None, generates default path.
            
        Returns:
            Path to exported file
        """
        if output_path is None:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            output_path = f"logs/budget_usage_{timestamp}.json"
        
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        export_data = {
            "exported_at": datetime.now(timezone.utc).isoformat(),
            "budget_status": self.get_status(),
            "usage_by_step": self.get_usage_by_step(),
            "detailed_entries": [asdict(entry) for entry in self.entries]
        }
        
        with open(output_file, 'w') as f:
            json.dump(export_data, f, indent=2)
        
        logger.info(f"Budget usage exported to {output_path}")
        return str(output_path)