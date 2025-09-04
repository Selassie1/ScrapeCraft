"""
Main API router for ScrapeCraft API v1
"""

from fastapi import APIRouter

from app.api.v1.endpoints import jobs, extraction, health, queue

api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
api_router.include_router(extraction.router, prefix="/extraction", tags=["extraction"])
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(queue.router, prefix="/queue", tags=["queue"])

