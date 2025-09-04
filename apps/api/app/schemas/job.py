"""
Pydantic schemas for job-related models
"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class JobCreateRequest(BaseModel):
    """Request model for creating a job"""
    url: str = Field(..., description="URL to crawl")
    max_pages: Optional[int] = Field(200, description="Maximum pages to crawl")
    respect_robots: Optional[bool] = Field(True, description="Respect robots.txt")
    include_subdomains: Optional[bool] = Field(False, description="Include subdomains")


class JobCreateResponse(BaseModel):
    """Response model for job creation"""
    job_id: str = Field(..., description="Unique job identifier")


class JobResponse(BaseModel):
    """Response model for job details"""
    id: str
    url: str
    status: str
    created_at: str  # SQLite returns as string
    updated_at: Optional[str] = None
    completed_at: Optional[str] = None
    error_message: Optional[str] = None
    max_pages: int
    respect_robots: bool
    include_subdomains: bool
    total_pages: int = 0
    processed_pages: int = 0
    total_emails: int = 0

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    """Response model for job list"""
    jobs: List[JobResponse]
    total: int
    skip: int
    limit: int


class JobProgress(BaseModel):
    """Model for job progress updates"""
    job_id: str
    status: str
    pages_crawled: int
    rows_found: int
    progress_percentage: float
    estimated_time_remaining: Optional[int] = None


class JobError(BaseModel):
    """Model for job errors"""
    job_id: str
    error: str
    details: Optional[dict] = None

