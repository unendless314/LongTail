"""Main analysis flow for Phase 7."""

from datetime import datetime
from pathlib import Path
from typing import Dict, Any

from prefect import flow, get_run_logger
from prefect.context import get_run_context

from ..core.config import settings
from ..tasks.step1_filter import filter_articles_by_title
from ..tasks.step2_crawl import crawl_articles
from ..tasks.step3_analyze import analyze_projects
from ..utils.budget import BudgetManager
from ..utils.run_id import generate_run_id


@flow(name="Phase 7 Analysis Pipeline", log_prints=True)
def phase7_analysis_pipeline(
    input_file: str = None,
    max_budget: float = None,
    dry_run: bool = False
) -> Dict[str, Any]:
    """
    Main analysis pipeline for discovering crypto projects.
    
    Args:
        input_file: Path to Phase 1 CSV file (optional, uses config default)
        max_budget: Budget override (optional, uses config default)
        dry_run: Run without making API calls (optional, default False)
    
    Returns:
        Dictionary with pipeline results and statistics
    """
    logger = get_run_logger()
    context = get_run_context()
    
    # Generate run ID
    run_id = generate_run_id()
    logger.info(f"Starting Phase 7 pipeline with run_id: {run_id}")
    
    # Initialize budget manager
    budget = BudgetManager(
        max_budget=max_budget or settings.max_budget_usd,
        run_id=run_id
    )
    
    # Prepare input/output paths
    input_path = input_file or str(settings.input_path)
    output_dir = settings.output_path / run_id
    output_dir.mkdir(parents=True, exist_ok=True)
    
    logger.info(f"Input: {input_path}")
    logger.info(f"Output: {output_dir}")
    logger.info(f"Budget: ${budget.max_budget}")
    logger.info(f"Dry run: {dry_run}")
    
    # Step 1: Filter articles by title relevance
    logger.info("🔍 Step 1: Filtering articles by title...")
    filtered_articles = filter_articles_by_title(
        input_file=input_path,
        output_dir=str(output_dir),
        budget_manager=budget,
        dry_run=dry_run
    )
    
    # Step 2: Crawl article content
    logger.info("🕷️ Step 2: Crawling article content...")
    crawled_articles = crawl_articles(
        articles=filtered_articles,
        output_dir=str(output_dir),
        dry_run=dry_run
    )
    
    # Step 3: Analyze for project discovery
    logger.info("🧠 Step 3: Analyzing for project discovery...")
    discovered_projects = analyze_projects(
        articles=crawled_articles,
        output_dir=str(output_dir),
        budget_manager=budget,
        dry_run=dry_run
    )
    
    # Generate final summary
    results = {
        "run_id": run_id,
        "input_file": input_path,
        "output_dir": str(output_dir),
        "budget_used": budget.total_spent,
        "budget_limit": budget.max_budget,
        "articles_processed": len(filtered_articles),
        "articles_crawled": len(crawled_articles),
        "projects_discovered": len(discovered_projects),
        "dry_run": dry_run,
        "completed_at": datetime.utcnow().isoformat()
    }
    
    logger.info("✅ Pipeline completed successfully!")
    logger.info(f"📊 Results: {results}")
    
    return results


if __name__ == "__main__":
    # Run the pipeline directly
    result = phase7_analysis_pipeline()
    print(f"Pipeline completed with run_id: {result['run_id']}")