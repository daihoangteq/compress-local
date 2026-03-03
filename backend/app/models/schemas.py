from pydantic import BaseModel
from enum import Enum


class MediaType(str, Enum):
    VIDEO = "video"
    IMAGE = "image"


class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class JobResponse(BaseModel):
    """Response model for a compression job."""

    job_id: str
    status: JobStatus
    media_type: MediaType
    original_filename: str
    original_size: int
    compressed_size: int | None = None
    compression_ratio: float | None = None
    download_url: str | None = None
    error: str | None = None


class JobListResponse(BaseModel):
    """Response model for listing all jobs."""

    jobs: list[JobResponse]
    total: int


class HealthResponse(BaseModel):
    """Response model for health check."""

    status: str
    ffmpeg: bool
