#!/usr/bin/env python3
"""
Real ScrapeCraft worker that runs from the API directory with access to all modules
"""

import asyncio
import sys
from pathlib import Path

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

from arq import Worker
from arq.connections import RedisSettings
from app.core.config import settings
from app.core.logging import setup_logging, get_logger

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Import crawler components from worker directory
worker_app_path = Path(__file__).parent.parent / "worker" / "app"
sys.path.insert(0, str(worker_app_path))

from crawler.engine import CrawlerEngine, CrawlConfig

async def process_crawl_job(ctx, job_id: str, **kwargs):
    """Process a crawl job with real crawling capabilities"""
    from app.core.database import get_db
    from datetime import datetime
    
    logger.info(f"Starting real crawl job processing job_id={job_id}")
    
    try:
        # Get database connection
        db = get_db()
        
        # Get job details
        job = db.get_job(job_id)
        if not job:
            logger.error(f"Job not found: {job_id}")
            return {"success": False, "error": "Job not found"}
        
        logger.info(f"Processing job for URL: {job['url']} job_id={job_id}")
        
        # Update job to running
        db.update_job(job_id, {"status": "running"})
        logger.info(f"Job status updated to running job_id={job_id}")
        
        # Create crawler configuration
        config = CrawlConfig(
            max_pages=job.get('max_pages', 10),
            respect_robots=job.get('respect_robots', True),
            include_subdomains=job.get('include_subdomains', False),
            rate_limit_delay=2.0,
            request_timeout=30,
            max_retries=3,
            use_javascript=True,  # Enable JavaScript rendering for dynamic sites
            concurrent_requests=3
        )
        
        # Initialize and start crawler
        crawler = CrawlerEngine(config)
        await crawler.start()
        
        try:
            # Start crawling
            logger.info(f"Starting crawler for URL: {job['url']} job_id={job_id}")
            crawl_results = await crawler.crawl_website(job['url'], job_id)
        finally:
            # Clean up crawler resources
            await crawler.stop()
        
        # Process results and save to database
        total_emails = 0
        page_results = crawl_results.get("results", [])
        total_pages = len(page_results)
        processed_pages = 0
        
        logger.info(f"Crawl completed with {total_pages} pages job_id={job_id}")
        
        for page_result in page_results:
            logger.info(f"Processing page: {page_result.url} success={page_result.success} job_id={job_id}")
            if hasattr(page_result, 'extracted_data') and page_result.extracted_data:
                logger.info(f"Extracted data keys: {list(page_result.extracted_data.keys())} job_id={job_id}")
                if 'emails' in page_result.extracted_data:
                    logger.info(f"Found {len(page_result.extracted_data['emails'])} emails on page {page_result.url} job_id={job_id}")
        
        for page_result in page_results:
            if page_result.success and page_result.extracted_data:
                # Save extracted data as a row
                try:
                    # Save the extracted data to database
                    db.create_row(job_id, page_result.url, page_result.extracted_data)
                    
                    # Count emails
                    extracted_data = page_result.extracted_data
                    if 'emails' in extracted_data:
                        total_emails += len(extracted_data['emails'])
                    if 'email' in extracted_data:
                        total_emails += 1
                        
                    processed_pages += 1
                    logger.info(f"Saved data for page: {page_result.url} job_id={job_id}")
                except Exception as save_error:
                    logger.error(f"Failed to save page data: {save_error} job_id={job_id}")
        
        # Update job to completed with statistics
        db.update_job(job_id, {
            "status": "completed",
            "completed_at": datetime.now().isoformat(),
            "total_pages": total_pages,
            "processed_pages": processed_pages,
            "total_emails": total_emails
        })
        
        logger.info(f"Job completed successfully: {total_emails} emails found across {processed_pages} pages job_id={job_id}")
        
        return {
            "success": True,
            "job_id": job_id,
            "message": f"Crawling completed. Found {total_emails} emails across {processed_pages} pages"
        }
        
    except Exception as e:
        logger.error(f"Job processing failed job_id={job_id} error={str(e)}")
        
        # Update job as failed
        try:
            db.update_job(job_id, {
                "status": "failed",
                "error_message": str(e),
                "completed_at": datetime.now().isoformat()
            })
        except Exception as db_error:
            logger.error(f"Failed to update job status job_id={job_id} error={str(db_error)}")
        
        return {
            "success": False,
            "job_id": job_id,
            "error": str(e)
        }

async def health_check(ctx, **kwargs):
    """Health check task for worker"""
    return "Real crawler worker is healthy"

# Redis settings
redis_settings = RedisSettings(
    host="localhost",
    port=6379,
    database=0,
)

# Worker startup and shutdown functions
async def startup(ctx):
    """Called when worker starts"""
    logger.info("ScrapeCraft real crawler worker starting up")

async def shutdown(ctx):
    """Called when worker shuts down"""
    logger.info("ScrapeCraft real crawler worker shutting down")

def main():
    """Main function to run the worker"""
    print("Starting ScrapeCraft Real Crawler Worker...")
    
    worker = Worker(
        functions=[process_crawl_job, health_check],
        redis_settings=redis_settings,
        on_startup=startup,
        on_shutdown=shutdown,
        job_timeout=3600,
        keep_result=86400,
        max_tries=3,
    )
    
    worker.run()

if __name__ == "__main__":
    main()
