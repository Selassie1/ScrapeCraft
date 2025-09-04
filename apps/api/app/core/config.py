"""
Configuration settings for ScrapeCraft API
"""

import os
from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0", env="API_HOST")
    api_port: int = Field(default=8000, env="API_PORT")
    debug: bool = Field(default=True, env="DEBUG")
    environment: str = Field(default="development", env="ENVIRONMENT")
    
    # CORS Configuration
    allowed_origins: List[str] = Field(
        default=["http://localhost:3000"],
        env="ALLOWED_ORIGINS"
    )
    allowed_hosts: List[str] = Field(
        default=["localhost", "127.0.0.1"],
        env="ALLOWED_HOSTS"
    )
    
    # Database Configuration
    database_url: str = Field(
        default="sqlite:///./scrapecraft.db",
        env="DATABASE_URL"
    )
    
    # Redis Configuration
    redis_url: str = Field(
        default="redis://localhost:6379",
        env="REDIS_URL"
    )
    
    # Crawler Configuration
    crawl_max_concurrency: int = Field(default=5, env="CRAWL_MAX_CONCURRENCY")
    crawl_rate_limit_rps: float = Field(default=2.0, env="CRAWL_RATE_LIMIT_RPS")
    crawl_max_pages: int = Field(default=200, env="CRAWL_MAX_PAGES")
    crawl_default_timeout: int = Field(default=30, env="CRAWL_DEFAULT_TIMEOUT")
    crawl_retry_attempts: int = Field(default=3, env="CRAWL_RETRY_ATTEMPTS")
    
    # Playwright Configuration
    playwright_browsers_path: str = Field(
        default="/ms-playwright",
        env="PLAYWRIGHT_BROWSERS_PATH"
    )
    playwright_headless: bool = Field(default=True, env="PLAYWRIGHT_HEADLESS")
    
    # Security Configuration
    secret_key: str = Field(
        default="your-secret-key-here-change-in-production",
        env="SECRET_KEY"
    )
    jwt_secret: str = Field(
        default="your-jwt-secret-here-change-in-production",
        env="JWT_SECRET"
    )
    
    # Rate Limiting
    rate_limit_per_minute: int = Field(default=60, env="RATE_LIMIT_PER_MINUTE")
    rate_limit_per_ip: int = Field(default=30, env="RATE_LIMIT_PER_IP")
    
    # File Storage
    artifact_storage_path: str = Field(
        default="./data/artifacts",
        env="ARTIFACT_STORAGE_PATH"
    )
    artifact_retention_hours: int = Field(
        default=72,
        env="ARTIFACT_RETENTION_HOURS"
    )
    
    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_format: str = Field(default="json", env="LOG_FORMAT")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


# Create global settings instance
settings = Settings()

# Parse comma-separated environment variables
if isinstance(settings.allowed_origins, str):
    settings.allowed_origins = [
        origin.strip() for origin in settings.allowed_origins.split(",")
    ]

if isinstance(settings.allowed_hosts, str):
    settings.allowed_hosts = [
        host.strip() for host in settings.allowed_hosts.split(",")
    ]

