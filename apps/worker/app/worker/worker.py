"""
Arq worker configuration and startup
"""

import os
import sys
from pathlib import Path

# Add the API app to Python path so we can import from it FIRST
current_file = Path(__file__).resolve()
print(f"Worker.py current file: {current_file}")

# From apps/worker/app/worker/worker.py, go up 4 levels to project root, then into apps/api
api_path = current_file.parent.parent.parent.parent.parent / "apps" / "api"
print(f"Worker.py calculated API path: {api_path}")
print(f"API path exists: {api_path.exists()}")

if api_path.exists():
    sys.path.insert(0, str(api_path))
    print(f"Worker.py added to sys.path: {api_path}")
else:
    raise ImportError(f"Cannot find API directory at {api_path}")

from arq import Worker
from arq.connections import RedisSettings

# Change to API directory to avoid import conflicts
original_cwd = os.getcwd()
os.chdir(str(api_path))

# Now import API modules directly
from app.core.config import settings
from app.core.logging import setup_logging, get_logger

# Change back to original directory
os.chdir(original_cwd)

from .tasks import FUNCTIONS

# Setup logging
setup_logging()
logger = get_logger(__name__)

# Redis settings for worker
redis_settings = RedisSettings(
    host=settings.redis_url.split("://")[1].split(":")[0] if ":" in settings.redis_url else "localhost",
    port=int(settings.redis_url.split(":")[-1]) if settings.redis_url.split(":")[-1].isdigit() else 6379,
    database=0,
)

# Worker startup and shutdown functions
async def startup(ctx):
    """Called when worker starts"""
    logger.info("ScrapeCraft worker starting up")
    ctx['startup_time'] = "Worker started successfully"

async def shutdown(ctx):
    """Called when worker shuts down"""
    logger.info("ScrapeCraft worker shutting down")

def create_worker():
    """Create and return a configured worker instance"""
    return Worker(
        functions=FUNCTIONS,
        redis_settings=redis_settings,
        on_startup=startup,
        on_shutdown=shutdown,
        job_timeout=3600,
        keep_result=86400,
        max_tries=3,
    )

if __name__ == "__main__":
    # Run worker directly
    worker = create_worker()
    worker.run()