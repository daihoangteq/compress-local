
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class Job:
    """In-memory representation of a compression job."""

    job_id: str
    status: JobStatus = JobStatus.PENDING
    media_type: str = ""
    original_filename: str = ""
    original_size: int = 0
    compressed_size: Optional[int] = None
    compression_ratio: Optional[float] = None
    output_filename: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None


class JobStore:
    """Thread-safe in-memory job store."""

    def __init__(self):
        self._jobs: dict[str, Job] = {}
        self._lock = asyncio.Lock()

    async def create(self, job_id: str, **kwargs) -> Job:
        async with self._lock:
            job = Job(job_id=job_id, **kwargs)
            self._jobs[job_id] = job
            return job

    async def get(self, job_id: str) -> Optional[Job]:
        return self._jobs.get(job_id)

    async def update(self, job_id: str, **kwargs) -> Optional[Job]:
        async with self._lock:
            job = self._jobs.get(job_id)
            if job:
                for key, value in kwargs.items():
                    setattr(job, key, value)
            return job

    async def list_all(self) -> list[Job]:
        return list(self._jobs.values())

    async def delete(self, job_id: str) -> None:
        async with self._lock:
            self._jobs.pop(job_id, None)

    async def clear(self) -> None:
        async with self._lock:
            self._jobs.clear()


# Singleton instance
job_store = JobStore()
