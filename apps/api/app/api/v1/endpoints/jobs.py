"""
Jobs endpoint for managing crawling jobs
"""

import uuid
from datetime import datetime
from typing import List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks

from app.core.database import get_db
from app.core.logging import get_logger
from app.core.config import settings
from app.schemas.job import (
    JobCreateRequest, JobCreateResponse, JobResponse, JobListResponse
)
from app.services.arq_service import enqueue_crawl_job

router = APIRouter()
logger = get_logger(__name__)


@router.post("/", response_model=JobCreateResponse)
async def create_job(
    job_request: JobCreateRequest,
    background_tasks: BackgroundTasks,
    db=Depends(get_db)
):
    """Create a new crawling job"""
    
    # Generate unique job ID
    job_id = str(uuid.uuid4())
    
    # Create job data
    job_data = {
        "id": job_id,
        "url": job_request.url,
        "status": "pending",
        "max_pages": job_request.max_pages or settings.crawl_max_pages,
        "respect_robots": job_request.respect_robots,
        "include_subdomains": job_request.include_subdomains,
    }
    
    try:
        job = db.create_job(job_data)
        
        logger.info(f"Job created successfully: {job_id} for URL: {job_request.url}")
        
        # Enqueue job for processing in background
        background_tasks.add_task(enqueue_crawl_job, job_id)
        
        return JobCreateResponse(job_id=job_id)
        
    except Exception as e:
        logger.error(f"Failed to create job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to create job")


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: str,
    db=Depends(get_db)
):
    """Get job details by ID"""
    
    job = db.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    return JobResponse(**job)


@router.get("/", response_model=JobListResponse)
async def list_jobs(
    skip: int = 0,
    limit: int = 100,
    db=Depends(get_db)
):
    """List all jobs with pagination"""
    
    jobs = db.list_jobs(limit=limit, offset=skip)
    total = len(db.list_jobs(limit=10000))  # Get total count (simplified)
    
    return JobListResponse(
        jobs=[JobResponse(**job) for job in jobs],
        total=total,
        skip=skip,
        limit=limit
    )


@router.delete("/{job_id}")
async def delete_job(
    job_id: str,
    db=Depends(get_db)
):
    """Delete a job and all associated data"""
    
    job = db.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    try:
        success = db.delete_job(job_id)
        
        if success:
            logger.info(f"Job deleted successfully: {job_id}")
            return {"message": "Job deleted successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to delete job")
        
    except Exception as e:
        logger.error(f"Failed to delete job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to delete job")


@router.post("/{job_id}/cancel")
async def cancel_job(
    job_id: str,
    db=Depends(get_db)
):
    """Cancel a running job"""
    
    job = db.get_job(job_id)
    
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    if job["status"] not in ["pending", "queued", "running"]:
        raise HTTPException(status_code=400, detail="Job cannot be cancelled")
    
    try:
        updates = {
            "status": "cancelled",
            "completed_at": datetime.utcnow().isoformat()
        }
        
        updated_job = db.update_job(job_id, updates)
        
        if updated_job:
            logger.info(f"Job cancelled successfully: {job_id}")
            return {"message": "Job cancelled successfully"}
        else:
            raise HTTPException(status_code=500, detail="Failed to cancel job")
        
    except Exception as e:
        logger.error(f"Failed to cancel job {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to cancel job")