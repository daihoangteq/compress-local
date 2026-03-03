import uuid
from datetime import datetime
from pathlib import Path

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
):
    """Background task: compress a video and update the job store."""
    try:
        await job_store.update(job_id, status=JobStatus.PROCESSING)
        result = await video_compressor.compress(
            input_path=input_path,
            quality=quality,
            resolution=resolution,
            output_format=output_format,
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
    output_format: str | None,
    strip_metadata: bool,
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


@router.post("/compress/video", response_model=JobResponse)
async def compress_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    quality: str = Form("medium"),
    resolution: str = Form("original"),
    output_format: str = Form("mp4"),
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
        _process_video, job_id, input_path, quality, resolution, output_format
    )

    return _job_to_response(job)


@router.post("/compress/image", response_model=JobResponse)
async def compress_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    quality: str = Form("medium"),
    max_dimension: str = Form("original"),
    output_format: str = Form(None),
    strip_metadata: str = Form("true"),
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
    )

    return _job_to_response(job)


@router.get("/status/{job_id}", response_model=JobResponse)
async def get_status(job_id: str):
    """Get the status of a compression job."""
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _job_to_response(job)


@router.get("/download/{filename}")
async def download_file(filename: str):
    """Download a compressed file."""
    file_path = settings.output_dir / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream",
    )


@router.get("/jobs", response_model=JobListResponse)
async def list_jobs():
    """List all compression jobs."""
    jobs = await job_store.list_all()
    return {
        "jobs": [_job_to_response(j) for j in jobs],
        "total": len(jobs),
    }


@router.delete("/jobs/{job_id}", status_code=204)
async def delete_job(job_id: str):
    """Delete a job and its output file."""
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    # Clean up output file
    if job.output_filename:
        cleanup_file(settings.output_dir / job.output_filename)

    await job_store.delete(job_id)
