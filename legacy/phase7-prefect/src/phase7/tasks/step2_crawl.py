"""Step 2: Crawl article content using multi-layer strategy."""

import json
from pathlib import Path
from typing import List, Dict, Any

from prefect import task, get_run_logger
import requests
from bs4 import BeautifulSoup


@task(name="Crawl Articles Content")
def crawl_articles(
    articles: List[Dict[str, Any]],
    output_dir: str,
    dry_run: bool = False
) -> List[Dict[str, Any]]:
    """
    Crawl full content from filtered articles.
    
    Args:
        articles: Filtered articles from Step 1
        output_dir: Output directory for results
        dry_run: Skip actual crawling if True
        
    Returns:
        List of articles with full content
    """
    logger = get_run_logger()
    
    crawled_articles = []
    
    for i, article in enumerate(articles):
        url = article.get("url")
        title = article.get("title", "Unknown")
        
        logger.info(f"[{i+1}/{len(articles)}] Crawling: {title}")
        
        if dry_run:
            logger.info("🧪 Dry run mode: Using mock content")
            crawled_articles.append({
                **article,
                "content": f"Mock content for article: {title}",
                "content_length": 1000,
                "crawl_status": "success",
                "crawl_method": "mock"
            })
        else:
            # Implement actual crawling
            try:
                # Simple requests-based crawling (TODO: Add Crawl4AI integration)
                logger.info(f"Fetching {url}")
                response = requests.get(url, timeout=30)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extract text content (basic implementation)
                content = soup.get_text(separator=' ', strip=True)
                
                crawled_articles.append({
                    **article,
                    "content": content[:5000],  # Limit content length
                    "content_length": len(content),
                    "crawl_status": "success", 
                    "crawl_method": "requests"
                })
                
                logger.info(f"✅ Crawled {len(content)} characters")
                
            except Exception as e:
                logger.warning(f"❌ Failed to crawl {url}: {e}")
                crawled_articles.append({
                    **article,
                    "content": "",
                    "content_length": 0,
                    "crawl_status": "failed",
                    "crawl_error": str(e)
                })
    
    # Save results
    output_file = Path(output_dir) / "step2_crawled_articles.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump({
            "metadata": {
                "step": "step2_crawl",
                "total_articles": len(articles),
                "successful_crawls": len([a for a in crawled_articles if a.get("crawl_status") == "success"]),
                "failed_crawls": len([a for a in crawled_articles if a.get("crawl_status") == "failed"]),
                "dry_run": dry_run
            },
            "articles": crawled_articles
        }, f, ensure_ascii=False, indent=2)
    
    successful = len([a for a in crawled_articles if a.get("crawl_status") == "success"])
    logger.info(f"✅ Step 2 complete: {successful}/{len(articles)} articles crawled successfully")
    
    return crawled_articles