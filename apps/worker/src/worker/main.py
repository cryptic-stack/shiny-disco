"""Async worker for background job processing."""

import asyncio
import logging

from src.config.settings import settings

logging.basicConfig(level=settings.worker_log_level)
logger = logging.getLogger(__name__)


async def main():
    """Start worker."""
    logger.info("Starting cyber range worker")
    logger.info(f"Concurrency: {settings.worker_concurrency}")
    logger.info(f"Timeout: {settings.worker_timeout}s")

    # TODO: Implement job queue processing
    # This will use RQ or Celery to process:
    # - Lab provisioning jobs
    # - Lab reset/destroy jobs
    # - NetBird sync jobs
    # - Scenario ingestion jobs
    # - Cleanup jobs

    # For now, just sleep
    try:
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Worker shutdown")


if __name__ == "__main__":
    asyncio.run(main())
