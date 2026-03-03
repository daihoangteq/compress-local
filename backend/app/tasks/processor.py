import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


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
    compressed_size: int | None = None
    compression_ratio: float | None = None
    output_filename: str | None = None
    error: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: datetime | None = None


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

    async def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    async def update(self, job_id: str, **kwargs) -> Job | None:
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


# Singleton instance
job_store = JobStore()
