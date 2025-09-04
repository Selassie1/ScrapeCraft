"""
Queue management and monitoring endpoints
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any

from app.services.arq_service import get_queue_status, get_job_status
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/status")
async def get_queue_status_endpoint() -> Dict[str, Any]:
    """Get current queue status and health"""
    try:
        status = await get_queue_status()
        return status
    except Exception as e:
        logger.error(f"Failed to get queue status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get queue status")


@router.get("/job/{job_id}/arq-status")
async def get_job_arq_status(job_id: str) -> Dict[str, Any]:
    """Get detailed Arq status for a specific job"""
    try:
        status = await get_job_status(job_id)
        if status is None:
            return {"message": "Job not found in Arq queue", "arq_status": None}
        return {"arq_status": status}
    except Exception as e:
        logger.error(f"Failed to get job Arq status {job_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get job Arq status")
