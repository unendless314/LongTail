"""Step 1: Filter articles by title relevance using AI."""

import json
from pathlib import Path
from typing import List, Dict, Any

from prefect import task, get_run_logger
import pandas as pd

from ..utils.budget import BudgetManager


@task(name="Filter Articles by Title")
def filter_articles_by_title(
    input_file: str,
    output_dir: str,
    budget_manager: BudgetManager,
    dry_run: bool = False
) -> List[Dict[str, Any]]:
    """
    Filter Phase 1 articles by title relevance using AI analysis.
    
    Args:
        input_file: Path to Phase 1 CSV file
        output_dir: Output directory for results
        budget_manager: Budget tracking and control
        dry_run: Skip API calls if True
        
    Returns:
        List of filtered articles with relevance scores
    """
    logger = get_run_logger()
    
    # Load Phase 1 articles
    logger.info(f"Loading articles from {input_file}")
    df = pd.read_csv(input_file)
    logger.info(f"Loaded {len(df)} articles")
    
    if dry_run:
        logger.info("🧪 Dry run mode: Using mock relevance scores")
        # Mock filtering for dry run
        relevant_articles = []
        for idx, row in df.head(10).iterrows():  # Limit to 10 for dry run
            relevant_articles.append({
                "title": row["title"],
                "url": row["link"], 
                "relevance_score": 0.85,  # Mock score
                "is_urgent": False,
                "reasoning": "Mock analysis for dry run"
            })
    else:
        logger.info("🤖 Analyzing titles with AI...")
        # TODO: Implement actual AI title analysis
        # This would use OpenAI API to analyze title relevance
        relevant_articles = []
        
        # Placeholder for AI analysis
        logger.warning("AI analysis not implemented yet - returning empty results")
    
    # Save results
    output_file = Path(output_dir) / "step1_filtered_articles.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "step": "step1_filter",
                "total_input": len(df),
                "total_filtered": len(relevant_articles),
                "dry_run": dry_run
            },
            "articles": relevant_articles
        }, f, ensure_ascii=False, indent=2)
    
    logger.info(f"✅ Step 1 complete: {len(relevant_articles)} relevant articles saved to {output_file}")
    return relevant_articles