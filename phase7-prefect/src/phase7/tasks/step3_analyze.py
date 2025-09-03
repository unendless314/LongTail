"""Step 3: Analyze articles for project discovery using AI."""

import json
from pathlib import Path
from typing import List, Dict, Any

from prefect import task, get_run_logger

from ..utils.budget import BudgetManager


@task(name="Analyze Projects")
def analyze_projects(
    articles: List[Dict[str, Any]],
    output_dir: str,
    budget_manager: BudgetManager,
    dry_run: bool = False
) -> List[Dict[str, Any]]:
    """
    Analyze crawled articles to discover crypto projects.
    
    Args:
        articles: Crawled articles from Step 2
        output_dir: Output directory for results
        budget_manager: Budget tracking and control
        dry_run: Skip AI analysis if True
        
    Returns:
        List of discovered crypto projects
    """
    logger = get_run_logger()
    
    # Filter articles with successful crawls
    valid_articles = [a for a in articles if a.get("crawl_status") == "success"]
    logger.info(f"Analyzing {len(valid_articles)} successfully crawled articles")
    
    discovered_projects = []
    
    if dry_run:
        logger.info("🧪 Dry run mode: Using mock project discoveries")
        # Generate mock discoveries
        for i, article in enumerate(valid_articles[:3]):  # Limit to 3 for dry run
            discovered_projects.append({
                "project_name": f"Mock Project {i+1}",
                "project_symbol": f"MOCK{i+1}",
                "confidence_score": 0.9,
                "source_article": article.get("title"),
                "source_url": article.get("url"),
                "discovery_reasoning": "Mock analysis for dry run",
                "project_category": "DeFi",
                "is_unknown": True,
                "risk_level": "medium"
            })
    else:
        logger.info("🤖 Analyzing articles with AI for project discovery...")
        # TODO: Implement actual AI project analysis
        # This would use OpenAI API to extract project information
        
        # Placeholder for AI analysis
        logger.warning("AI project analysis not implemented yet - returning empty results")
    
    # Save results
    output_file = Path(output_dir) / "step3_discovered_projects.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "step": "step3_analyze",
                "articles_analyzed": len(valid_articles),
                "projects_discovered": len(discovered_projects),
                "dry_run": dry_run,
                "budget_used": budget_manager.total_spent,
                "budget_remaining": budget_manager.remaining_budget
            },
            "projects": discovered_projects
        }, f, ensure_ascii=False, indent=2)
    
    logger.info(f"✅ Step 3 complete: {len(discovered_projects)} projects discovered")
    logger.info(f"💰 Budget used: ${budget_manager.total_spent:.2f} / ${budget_manager.max_budget:.2f}")
    
    return discovered_projects