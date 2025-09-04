"""
Arq worker tasks for processing crawling jobs
"""

import asyncio
import sys
import os
from datetime import datetime
from typing import Dict, Any, Optional
from pathlib import Path

# Add the API app to Python path so we can import from it
import sys
import os
from pathlib import Path

# Calculate API path more robustly
current_file = Path(__file__).resolve()
print(f"Tasks.py current file: {current_file}")

# From apps/worker/app/worker/tasks.py, go up 4 levels to project root, then into apps/api
api_path = current_file.parent.parent.parent.parent.parent / "apps" / "api"
print(f"Tasks.py calculated API path: {api_path}")
print(f"API path exists: {api_path.exists()}")

if api_path.exists():
    sys.path.insert(0, str(api_path))
    print(f"Tasks.py added to sys.path: {api_path}")
    
    # Change working directory to API directory so database path is correct
    os.chdir(str(api_path))
    print(f"Tasks.py changed working directory to: {api_path}")
else:
    raise ImportError(f"Cannot find API directory at {api_path}")

# Change to API directory to avoid import conflicts
original_cwd = os.getcwd()
os.chdir(str(api_path))

# Import API modules directly
from app.core.database import get_db
from app.core.logging import get_logger, setup_logging

# Change back and import crawler components from worker's app directory
os.chdir(original_cwd)
current_worker_dir = current_file.parent.parent
sys.path.insert(0, str(current_worker_dir))
from crawler.engine import CrawlerEngine, CrawlConfig

# Setup logging for worker
setup_logging()
logger = get_logger(__name__)

async def process_crawl_job(ctx, job_id: str, **kwargs) -> Dict[str, Any]:
    """
    Main task function for processing crawl jobs
    
    Args:
        ctx: Arq context
        job_id: Unique job identifier
        
    Returns:
        Dict with job processing results
    """
    logger.info(f"Starting to process crawl job job_id={job_id}")
    
    try:
        # Get database connection
        db = get_db()
        
        # Get job details
        job = db.get_job(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found in database")
        
        # Update job status to running
        db.update_job(job_id, {
            "status": "running",
            "updated_at": datetime.utcnow().isoformat()
        })
        
        logger.info(f"Job status updated to running job_id={job_id} url={job['url']}")
        
        # Extract job parameters
        url = job["url"]
        max_pages = job["max_pages"]
        respect_robots = job["respect_robots"]
        include_subdomains = job["include_subdomains"]
        
        # Run actual crawling process
        result = await run_crawling_process(
            ctx, job_id, url, max_pages, respect_robots, include_subdomains
        )
        
        # Update job as completed
        db.update_job(job_id, {
            "status": "completed",
            "completed_at": datetime.utcnow().isoformat(),
            "total_pages": result["pages_crawled"],
            "processed_pages": result["pages_crawled"],
            "total_emails": result["emails_found"],
            "updated_at": datetime.utcnow().isoformat()
        })
        
        logger.info(f"Job completed successfully", 
                   job_id=job_id, 
                   pages_crawled=result["pages_crawled"],
                   emails_found=result["emails_found"])
        
        return {
            "success": True,
            "job_id": job_id,
            "pages_crawled": result["pages_crawled"],
            "emails_found": result["emails_found"],
            "message": "Job completed successfully"
        }
        
    except Exception as e:
        logger.error(f"Job processing failed job_id={job_id} error={str(e)}")
        
        # Update job as failed
        try:
            db = get_db()
            db.update_job(job_id, {
                "status": "failed",
                "error_message": str(e),
                "completed_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            })
        except Exception as db_error:
            logger.error(f"Failed to update job status job_id={job_id} error={str(db_error)}")
        
        return {
            "success": False,
            "job_id": job_id,
            "error": str(e),
            "message": "Job processing failed"
        }

async def run_crawling_process(
    ctx, 
    job_id: str, 
    url: str, 
    max_pages: int, 
    respect_robots: bool, 
    include_subdomains: bool
) -> Dict[str, Any]:
    """
    Run the actual crawling process using the CrawlerEngine
    """
    logger.info(f"Starting real crawl job_id={job_id} url={url} max_pages={max_pages}")
    
    db = get_db()
    
    # Configure crawler
    config = CrawlConfig(
        max_pages=max_pages,
        max_depth=3,  # Reasonable depth limit
        respect_robots=respect_robots,
        include_subdomains=include_subdomains,
        rate_limit_delay=2.0,  # 2 second delay between requests
        request_timeout=30,
        max_retries=3,
        use_javascript=False,  # Start with HTTP-only crawling
        concurrent_requests=2  # Conservative concurrency
    )
    
    try:
        # Run crawler
        async with CrawlerEngine(config) as crawler:
            crawl_results = await crawler.crawl_website(url, job_id)
            
            # Process and store results
            pages_crawled = 0
            emails_found = 0
            
            for result in crawl_results["results"]:
                if result.success and result.extracted_data:
                    pages_crawled += 1
                    
                    # Count emails
                    emails = result.extracted_data.get("emails", [])
                    emails_found += len(emails)
                    
                    # Store extracted data in database
                    db.create_row(
                        job_id=job_id,
                        source_url=result.url,
                        extracted_data=result.extracted_data
                    )
                    
                    # Update progress periodically
                    if pages_crawled % 5 == 0:  # Every 5 pages
                        db.update_job(job_id, {
                            "processed_pages": pages_crawled,
                            "total_emails": emails_found,
                            "updated_at": datetime.utcnow().isoformat()
                        })
                        
                        logger.info(f"Crawl progress update", 
                                   job_id=job_id, 
                                   pages_crawled=pages_crawled,
                                   emails_found=emails_found)
            
            # Final statistics
            stats = crawl_results["statistics"]
            logger.info(f"Crawl completed", 
                       job_id=job_id,
                       total_pages=stats["total_pages"],
                       successful_pages=stats["successful_pages"],
                       failed_pages=stats["failed_pages"],
                       total_emails=stats["total_emails"],
                       duration=stats["crawl_duration"])
            
            return {
                "pages_crawled": stats["successful_pages"],
                "emails_found": stats["total_emails"],
                "total_pages": stats["total_pages"],
                "failed_pages": stats["failed_pages"],
                "crawl_duration": stats["crawl_duration"]
            }
    
    except Exception as e:
        logger.error(f"Crawling failed job_id={job_id} error={str(e)}")
        raise e

async def health_check(ctx, **kwargs) -> str:
    """Health check task for worker"""
    return "Worker is healthy"

# Task functions that Arq will recognize
FUNCTIONS = [
    process_crawl_job,
    health_check,
]
