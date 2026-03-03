import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.config import settings
from app.models.schemas import JobResponse, JobListResponse, MediaType
from app.services.image_service import image_compressor
from app.services.video_service import video_compressor
from app.tasks.processor import JobStatus, job_store
from app.utils.file_utils import cleanup_file, is_allowed_image, is_allowed_video, save_upload

router = APIRouter(tags=["compress"])


# ─── Helpers ────────────────────────────────────────────────────────────────────


def _job_to_response(job) -> dict:
    """Convert a Job dataclass to a JobResponse-compatible dict."""
    download_url = (
        f"/api/download/{job.output_filename}" if job.output_filename else None
    )
    return {
        "job_id": job.job_id,
        "status": job.status.value,
        "media_type": job.media_type,
        "original_filename": job.original_filename,
        "original_size": job.original_size,
        "compressed_size": job.compressed_size,
        "compression_ratio": job.compression_ratio,
        "download_url": download_url,
        "error": job.error,
    }


# ─── Background task runners ───────────────────────────────────────────────────


async def _process_video(
    job_id: str,
    input_path: Path,
    quality: str,
    resolution: str,
    output_format: str,
    original_stem: str = "",
):
    """Background task: compress a video and update the job store."""
    try:
        await job_store.update(job_id, status=JobStatus.PROCESSING)
        result = await video_compressor.compress(
            input_path=input_path,
            quality=quality,
            resolution=resolution,
            output_format=output_format,
            original_stem=original_stem or None,
        )
        await job_store.update(
            job_id,
            status=JobStatus.COMPLETED,
            compressed_size=result["compressed_size"],
            compression_ratio=result["compression_ratio"],
            output_filename=result["output_filename"],
            completed_at=datetime.utcnow(),
        )
    except Exception as e:
        await job_store.update(job_id, status=JobStatus.FAILED, error=str(e))
    finally:
        cleanup_file(input_path)


async def _process_image(
    job_id: str,
    input_path: Path,
    quality: str,
    max_dimension: str,
    output_format: Optional[str],
    strip_metadata: bool,
    original_stem: str = "",
):
    """Background task: compress an image and update the job store."""
    try:
        await job_store.update(job_id, status=JobStatus.PROCESSING)
        result = await image_compressor.compress(
            input_path=input_path,
            quality=quality,
            max_dimension=max_dimension,
            output_format=output_format,
            strip_metadata=strip_metadata,
            original_stem=original_stem or None,
        )
        await job_store.update(
            job_id,
            status=JobStatus.COMPLETED,
            compressed_size=result["compressed_size"],
            compression_ratio=result["compression_ratio"],
            output_filename=result["output_filename"],
            completed_at=datetime.utcnow(),
        )
    except Exception as e:
        await job_store.update(job_id, status=JobStatus.FAILED, error=str(e))
    finally:
        cleanup_file(input_path)


# ─── Endpoints ──────────────────────────────────────────────────────────────────


@router.post(
    "/compress/video",
    response_model=JobResponse,
    summary="Submit a video compression job",
    description=(
        "Upload a video file and queue it for background compression. "
        "Returns a job object immediately — poll `/api/status/{job_id}` "
        "until `status == completed`, then use `download_url` to fetch the result.\n\n"
        "**Quality presets:** `high` (CRF 20) · `medium` (CRF 28) · `low` (CRF 34) · `tiny` (CRF 40)\n\n"
        "**Resolution presets:** `original` · `1080p` · `720p` · `480p` · `360p`"
    ),
    responses={
        200: {"description": "Job created and queued"},
        400: {"description": "Unsupported file format"},
        413: {"description": "File exceeds size limit"},
    },
)
async def compress_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Video file to compress (mp4, mov, avi, mkv, webm, flv)"),
    quality: str = Form("medium", description="Quality preset: high | medium | low | tiny"),
    resolution: str = Form("original", description="Resolution preset: original | 1080p | 720p | 480p | 360p"),
    output_format: str = Form("mp4", description="Output container: mp4 | mov | webm | mkv"),
):
    """Upload and compress a video file."""
    # Validate extension
    if not file.filename or not is_allowed_video(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format. Allowed: {settings.video_extensions}",
        )

    # Save upload to disk
    input_path = await save_upload(file, settings.upload_dir)

    # Validate file size
    if input_path.stat().st_size > settings.max_file_size_bytes:
        cleanup_file(input_path)
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum: {settings.max_file_size_mb}MB",
        )

    # Create job
    job_id = uuid.uuid4().hex
    job = await job_store.create(
        job_id=job_id,
        media_type=MediaType.VIDEO.value,
        original_filename=file.filename,
        original_size=input_path.stat().st_size,
    )

    # Enqueue background compression
    background_tasks.add_task(
        _process_video, job_id, input_path, quality, resolution, output_format,
        Path(file.filename).stem,
    )

    return _job_to_response(job)


@router.post(
    "/compress/image",
    response_model=JobResponse,
    summary="Submit an image compression job",
    description=(
        "Upload an image file and queue it for background compression. "
        "Returns a job object immediately — poll `/api/status/{job_id}` "
        "until `status == completed`, then use `download_url` to fetch the result.\n\n"
        "**Quality presets:** `high` · `medium` · `low` · `tiny`\n\n"
        "**max_dimension:** Maximum width or height in pixels (e.g. `1920`), or `original` to keep dimensions."
    ),
    responses={
        200: {"description": "Job created and queued"},
        400: {"description": "Unsupported file format"},
        413: {"description": "File exceeds size limit"},
    },
)
async def compress_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Image file to compress (jpg, png, webp, gif, bmp, tiff)"),
    quality: str = Form("medium", description="Quality preset: high | medium | low | tiny"),
    max_dimension: str = Form("original", description="Max px for longest edge, or 'original'"),
    output_format: str = Form(None, description="Output format override: jpg | png | webp (defaults to source format)"),
    strip_metadata: str = Form("true", description="Remove EXIF/XMP metadata: true | false"),
):
    """Upload and compress an image file."""
    # Validate extension
    if not file.filename or not is_allowed_image(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format. Allowed: {settings.image_extensions}",
        )

    # Save upload to disk
    input_path = await save_upload(file, settings.upload_dir)

    # Validate file size
    if input_path.stat().st_size > settings.max_file_size_bytes:
        cleanup_file(input_path)
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum: {settings.max_file_size_mb}MB",
        )

    # Create job
    job_id = uuid.uuid4().hex
    job = await job_store.create(
        job_id=job_id,
        media_type=MediaType.IMAGE.value,
        original_filename=file.filename,
        original_size=input_path.stat().st_size,
    )

    # Parse strip_metadata from form string
    should_strip = strip_metadata.lower() in ("true", "1", "yes")

    # Enqueue background compression
    background_tasks.add_task(
        _process_image,
        job_id,
        input_path,
        quality,
        max_dimension,
        output_format if output_format else None,
        should_strip,
        Path(file.filename).stem,
    )

    return _job_to_response(job)


@router.get(
    "/status/{job_id}",
    response_model=JobResponse,
    summary="Poll job status",
    responses={
        200: {"description": "Job found — check `status` field"},
        404: {"description": "Job not found"},
    },
)
async def get_status(job_id: str):
    """Get the current status of a compression job."""
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _job_to_response(job)


@router.get(
    "/download/{filename}",
    summary="Download compressed file",
    response_description="Binary file download (application/octet-stream)",
    responses={
        200: {"description": "File stream"},
        404: {"description": "File not found"},
    },
)
async def download_file(filename: str):
    """Download a compressed output file by filename."""
    file_path = settings.output_dir / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream",
    )


@router.get(
    "/jobs",
    response_model=JobListResponse,
    summary="List all jobs",
    description="Returns every job currently held in the in-memory job store.",
)
async def list_jobs():
    """List all compression jobs."""
    jobs = await job_store.list_all()
    return {
        "jobs": [_job_to_response(j) for j in jobs],
        "total": len(jobs),
    }


@router.delete(
    "/jobs/{job_id}",
    status_code=204,
    summary="Delete a job",
    description="Removes the job from the store and deletes its output file from disk.",
    responses={
        204: {"description": "Job deleted"},
        404: {"description": "Job not found"},
    },
)
async def delete_job(job_id: str):
    """Delete a job and its output file."""
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Clean up output file
    if job.output_filename:
        cleanup_file(settings.output_dir / job.output_filename)

    await job_store.delete(job_id)


@router.delete(
    "/clear",
    status_code=200,
    summary="Clear all uploads and outputs",
    description="Deletes every file in the uploads and outputs directories and clears the in-memory job store.",
    responses={
        200: {"description": "Storage cleared — returns counts of deleted files"},
    },
)
async def clear_storage():
    """Wipe uploads/, outputs/ and the job store in one shot."""
    deleted = 0

    for directory in (settings.upload_dir, settings.output_dir):
        for f in directory.iterdir():
            if f.is_file():
                try:
                    f.unlink()
                    deleted += 1
                except OSError:
                    pass  # best-effort

    await job_store.clear()
    return {"deleted_files": deleted, "message": "Storage cleared"}
