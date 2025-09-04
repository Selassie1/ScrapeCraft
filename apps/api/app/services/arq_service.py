"""
Arq service for job queuing and management
"""

import asyncio
from typing import Optional, Dict, Any
import redis.asyncio as redis
from arq import create_pool
from arq.connections import RedisSettings

from app.core.config import settings
from app.core.logging import get_logger
from app.core.database import get_db

logger = get_logger(__name__)

# Redis settings for Arq
redis_settings = RedisSettings(
    host=settings.redis_url.split("://")[1].split(":")[0] if ":" in settings.redis_url else "localhost",
    port=int(settings.redis_url.split(":")[-1]) if settings.redis_url.split(":")[-1].isdigit() else 6379,
    database=0,
)

class ArqService:
    """Service for managing Arq job queue operations"""
    
    def __init__(self):
        self.pool = None
        self.redis_client = None
    
    async def get_pool(self):
        """Get or create Arq connection pool"""
        if not self.pool:
            try:
                self.pool = await create_pool(redis_settings)
                logger.info("Connected to Arq pool successfully")
            except Exception as e:
                logger.error(f"Failed to connect to Arq pool: {str(e)}")
                raise
        return self.pool
    
    async def get_redis_client(self):
        """Get or create Redis client for direct operations"""
        if not self.redis_client:
            try:
                self.redis_client = redis.Redis(
                    host=redis_settings.host,
                    port=redis_settings.port,
                    db=redis_settings.database,
                    decode_responses=True
                )
                await self.redis_client.ping()
                logger.info("Connected to Redis successfully")
            except Exception as e:
                logger.error(f"Failed to connect to Redis: {str(e)}")
                raise
        return self.redis_client
    
    async def enqueue_crawl_job(self, job_id: str) -> Optional[str]:
        """
        Enqueue a crawl job for processing
        
        Args:
            job_id: Unique identifier for the job
            
        Returns:
            Job reference ID from Arq or None if failed
        """
        try:
            pool = await self.get_pool()
            
            # Get job details from database
            db = get_db()
            job = db.get_job(job_id)
            
            if not job:
                logger.error(f"Job not found: {job_id}")
                return None
            
            # Enqueue the job with Arq
            job_ref = await pool.enqueue_job(
                'process_crawl_job',  # Function name in worker
                job_id,
                job_timeout=3600,  # 1 hour timeout
                _job_id=f"crawl_{job_id}",  # Custom job ID for tracking
            )
            
            logger.info(f"Crawl job enqueued successfully: {job_id} -> {job_ref.job_id}")
            
            # Update job status to queued
            db.update_job(job_id, {"status": "queued"})
            
            return job_ref.job_id
            
        except Exception as e:
            logger.error(f"Failed to enqueue crawl job {job_id}: {str(e)}")
            
            # Update job status to failed
            try:
                db = get_db()
                db.update_job(job_id, {
                    "status": "failed",
                    "error_message": f"Failed to enqueue job: {str(e)}"
                })
            except Exception as db_error:
                logger.error(f"Failed to update job status {job_id}: {str(db_error)}")
            
            return None
    
    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the current status of a job from Arq
        
        Args:
            job_id: Job identifier
            
        Returns:
            Job status dict or None if not found
        """
        try:
            pool = await self.get_pool()
            
            # Try to find the job in Arq
            arq_job_id = f"crawl_{job_id}"
            job_info = await pool.get_job(arq_job_id)
            
            if job_info:
                return {
                    "arq_job_id": job_info.job_id,
                    "status": job_info.status,
                    "enqueue_time": job_info.enqueue_time,
                    "start_time": job_info.start_time,
                    "finish_time": job_info.finish_time,
                    "result": job_info.result,
                    "success": job_info.success,
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get job status from Arq {job_id}: {str(e)}")
            return None
    
    async def cancel_job(self, job_id: str) -> bool:
        """
        Cancel a running job in Arq
        
        Args:
            job_id: Job identifier
            
        Returns:
            True if cancelled successfully, False otherwise
        """
        try:
            pool = await self.get_pool()
            
            # Try to abort the job in Arq
            arq_job_id = f"crawl_{job_id}"
            job_info = await pool.get_job(arq_job_id)
            
            if job_info and job_info.status in ["queued", "in_progress"]:
                await job_info.abort()
                logger.info(f"Job cancelled in Arq: {job_id} -> {arq_job_id}")
                
                # Update job status in database
                db = get_db()
                db.update_job(job_id, {"status": "cancelled"})
                
                return True
            else:
                logger.warning(f"Job not found or not cancellable in Arq: {job_id} -> {arq_job_id}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to cancel job {job_id}: {str(e)}")
            return False
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """
        Get overall queue status and health
        
        Returns:
            Queue status information
        """
        try:
            redis_client = await self.get_redis_client()
            
            # Get queue info
            queue_length = await redis_client.llen("arq:queue")
            
            # Get some basic Redis info
            info = await redis_client.info()
            
            return {
                "queue_length": queue_length,
                "redis_connected": True,
                "redis_version": info.get("redis_version"),
                "used_memory": info.get("used_memory_human"),
                "connected_clients": info.get("connected_clients"),
            }
            
        except Exception as e:
            logger.error(f"Failed to get queue status: {str(e)}")
            return {
                "queue_length": 0,
                "redis_connected": False,
                "error": str(e)
            }
    
    async def close(self):
        """Close connections"""
        if self.pool:
            self.pool.close()
            await self.pool.wait_closed()
        
        if self.redis_client:
            await self.redis_client.close()

# Global service instance
arq_service = ArqService()

# Convenience functions for backward compatibility
async def enqueue_crawl_job(job_id: str) -> Optional[str]:
    """Enqueue a crawl job for processing"""
    return await arq_service.enqueue_crawl_job(job_id)

async def get_job_status(job_id: str) -> Optional[Dict[str, Any]]:
    """Get the current status of a job"""
    return await arq_service.get_job_status(job_id)

async def cancel_job(job_id: str) -> bool:
    """Cancel a running job"""
    return await arq_service.cancel_job(job_id)

async def get_queue_status() -> Dict[str, Any]:
    """Get queue status"""
    return await arq_service.get_queue_status()