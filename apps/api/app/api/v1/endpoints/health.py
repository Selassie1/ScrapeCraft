"""
Health check endpoint for ScrapeCraft API
"""

from datetime import datetime
from fastapi import APIRouter, Depends

from app.core.database import get_db
from app.core.logging import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get("/")
async def health_check():
    """Basic health check endpoint"""
    return {
        "status": "healthy",
        "service": "scrapecraft-api",
        "timestamp": datetime.utcnow().isoformat()
    }


@router.get("/ready")
async def readiness_check(db=Depends(get_db)):
    """Readiness check - verifies database connectivity"""
    try:
        # Test database connection by getting a job list
        jobs = db.list_jobs(limit=1)
        
        return {
            "status": "ready",
            "database": "connected",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Database health check failed: {str(e)}")
        return {
            "status": "not_ready",
            "database": "disconnected",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }


@router.get("/live")
async def liveness_check():
    """Liveness check - verifies service is running"""
    return {
        "status": "alive",
        "service": "scrapecraft-api",
        "timestamp": datetime.utcnow().isoformat()
    }