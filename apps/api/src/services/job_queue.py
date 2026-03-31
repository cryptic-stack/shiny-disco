"""Simple async job queue using Redis."""

import json
import logging
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Optional

import redis.asyncio
from src.config.settings import settings

logger = logging.getLogger(__name__)


class JobStatus(str, Enum):
    """Job status enum."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Job:
    """Simple job representation."""

    def __init__(
        self,
        job_id: str,
        job_type: str,
        payload: dict,
        status: JobStatus = JobStatus.PENDING,
    ):
        """Initialize job."""
        self.job_id = job_id
        self.job_type = job_type
        self.payload = payload
        self.status = status
        self.created_at = datetime.utcnow()
        self.started_at: Optional[datetime] = None
        self.completed_at: Optional[datetime] = None
        self.result: Optional[dict] = None
        self.error: Optional[str] = None

    def to_dict(self) -> dict:
        """Convert to dict for Redis storage."""
        return {
            "job_id": self.job_id,
            "job_type": self.job_type,
            "payload": json.dumps(self.payload),
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "result": json.dumps(self.result) if self.result else None,
            "error": self.error,
        }


class JobQueue:
    """Simple async job queue backed by Redis."""

    def __init__(self):
        """Initialize job queue."""
        self.redis_client = None

    async def connect(self):
        """Connect to Redis."""
        if self.redis_client is None:
            self.redis_client = await redis.asyncio.from_url(
                settings.REDIS_URL,
                decode_responses=True,
            )

    async def enqueue(self, job_type: str, payload: dict) -> str:
        """
        Enqueue a job.

        Args:
            job_type: Type of job (e.g., "launch_lab", "reset_lab")
            payload: Job payload dict

        Returns:
            Job ID
        """
        await self.connect()

        job_id = str(uuid.uuid4())
        job = Job(job_id, job_type, payload)

        # Store in Redis hash
        key = f"job:{job_id}"
        await self.redis_client.hset(
            key,
            mapping=job.to_dict(),
        )

        # Add to queue list
        await self.redis_client.rpush(f"queue:{job_type}", job_id)

        logger.info(f"Enqueued job {job_id} of type {job_type}")
        return job_id

    async def get_job(self, job_id: str) -> Optional[Job]:
        """Get job by ID."""
        await self.connect()

        key = f"job:{job_id}"
        job_data = await self.redis_client.hgetall(key)

        if not job_data:
            return None

        # Reconstruct job
        job = Job(
            job_id=job_data["job_id"],
            job_type=job_data["job_type"],
            payload=json.loads(job_data["payload"]),
            status=JobStatus(job_data["status"]),
        )
        job.error = job_data.get("error")
        if job_data.get("result"):
            job.result = json.loads(job_data["result"])

        return job

    async def mark_running(self, job_id: str):
        """Mark job as running."""
        await self.connect()
        key = f"job:{job_id}"
        await self.redis_client.hset(
            key,
            mapping={
                "status": JobStatus.RUNNING.value,
                "started_at": datetime.utcnow().isoformat(),
            },
        )

    async def mark_completed(self, job_id: str, result: dict):
        """Mark job as completed."""
        await self.connect()
        key = f"job:{job_id}"
        await self.redis_client.hset(
            key,
            mapping={
                "status": JobStatus.COMPLETED.value,
                "completed_at": datetime.utcnow().isoformat(),
                "result": json.dumps(result),
            },
        )

    async def mark_failed(self, job_id: str, error: str):
        """Mark job as failed."""
        await self.connect()
        key = f"job:{job_id}"
        await self.redis_client.hset(
            key,
            mapping={
                "status": JobStatus.FAILED.value,
                "completed_at": datetime.utcnow().isoformat(),
                "error": error,
            },
        )

    async def dequeue(self, job_type: str) -> Optional[str]:
        """Get next job ID from queue (non-blocking)."""
        await self.connect()
        job_id = await self.redis_client.lpop(f"queue:{job_type}")
        return job_id

    async def close(self):
        """Close Redis connection."""
        if self.redis_client:
            await self.redis_client.close()


# Global job queue instance
_job_queue: Optional[JobQueue] = None


def get_job_queue() -> JobQueue:
    """Get global job queue instance."""
    global _job_queue
    if _job_queue is None:
        _job_queue = JobQueue()
    return _job_queue
