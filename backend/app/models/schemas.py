
from typing import Optional
from pydantic import BaseModel, Field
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

    job_id: str = Field(..., example="a3f1c2d4e5b6", description="Unique job identifier")
    status: JobStatus = Field(..., example=JobStatus.PENDING, description="Current job status")
    media_type: MediaType = Field(..., example=MediaType.VIDEO, description="Type of media being compressed")
    original_filename: str = Field(..., example="holiday.mp4", description="Original uploaded filename")
    original_size: int = Field(..., example=52428800, description="Original file size in bytes")
    compressed_size: Optional[int] = Field(None, example=15728640, description="Compressed file size in bytes (set on completion)")
    compression_ratio: Optional[float] = Field(None, example=0.3, description="compressed_size / original_size (set on completion)")
    download_url: Optional[str] = Field(None, example="/api/download/a3f1c2d4e5b6_holiday.mp4", description="Download path (set on completion)")
    error: Optional[str] = Field(None, example=None, description="Error message if the job failed")


class JobListResponse(BaseModel):
    """Response model for listing all jobs."""

    jobs: list[JobResponse] = Field(..., description="All jobs in the store")
    total: int = Field(..., example=3, description="Total number of jobs")


# Request models for compress endpoints
class CompressVideoRequest(BaseModel):
    quality: str = Field("medium", example="medium", description="One of: high, medium, low, tiny")
    resolution: str = Field("original", example="720p", description="One of: original, 1080p, 720p, 480p, 360p")
    output_format: str = Field("mp4", example="mp4", description="Output container: mp4, mov, webm, mkv")

class CompressImageRequest(BaseModel):
    quality: str = Field("medium", example="medium", description="One of: high, medium, low, tiny")
    max_dimension: str = Field("original", example="1920", description="Max width/height in px, or 'original'")
    output_format: Optional[str] = Field(None, example="webp", description="Output format override (jpg, png, webp). Defaults to source format.")
    strip_metadata: bool = Field(True, example=True, description="Remove EXIF/XMP metadata from output")

# --- ResizeImageRequest (resize step 01) ---
class ResizeImageRequest(BaseModel):
    """Request parameters for image resize."""

    width: int = Field(
        ...,
        gt=0,
        le=10000,
        example=800,
        description="Target width in pixels (1–10 000)",
    )
    height: int = Field(
        ...,
        gt=0,
        le=10000,
        example=600,
        description="Target height in pixels (1–10 000)",
    )
    maintain_aspect_ratio: bool = Field(
        False,
        example=False,
        description=(
            "When True the server will fit the image inside the width×height box "
            "while preserving the original aspect ratio (uses 'contain' strategy). "
            "When False the image is resized to exactly width×height."
        ),
    )
    resample: str = Field(
        "lanczos",
        example="lanczos",
        description="Resampling filter: lanczos | bilinear | nearest",
    )
    output_format: Optional[str] = Field(
        None,
        example="webp",
        description="Output format override (jpg, png, webp). Defaults to source format.",
    )

    # --- ConvertWebpRequest (convert-webp step 01) ---
    class ConvertWebpRequest(BaseModel):
        """Request parameters for converting an image to WebP format."""

        quality: int = Field(
            80,
            ge=0,
            le=100,
            example=80,
            description=(
                "Lossy encoding quality 0–100. Higher = better quality, larger file. "
                "Ignored when lossless=True."
            ),
        )
        lossless: bool = Field(
            False,
            example=False,
            description=(
                "When True, use lossless WebP encoding. "
                "When False, use lossy encoding with the specified quality."
            ),
        )
        strip_metadata: bool = Field(
            True,
            example=True,
            description="Remove EXIF/XMP/ICC metadata from the output file.",
        )
        preserve_animation: bool = Field(
            True,
            example=True,
            description=(
                "When True and the input is an animated GIF, produce an animated WebP. "
                "When False, only the first frame is converted."
            ),
        )


class HealthResponse(BaseModel):
    """Response model for health check."""

    status: str = Field(..., example="ok", description="'ok' when the service is running")
    ffmpeg: bool = Field(..., example=True, description="True when FFmpeg is installed and on PATH")
