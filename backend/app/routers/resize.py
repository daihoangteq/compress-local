import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from app.config import settings
from app.models.schemas import JobResponse, MediaType
from app.services.resize_service import image_resizer
from app.tasks.processor import JobStatus, job_store
from app.utils.file_utils import cleanup_file, is_allowed_image, save_upload

router = APIRouter(tags=["resize"])

VALID_RESAMPLE = {"lanczos", "bilinear", "nearest"}


def _job_to_response(job) -> dict:
    download_url = (
        f"/api/resize/download/{job.output_filename}" if job.output_filename else None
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


async def _process_resize(
    job_id: str,
    input_path: Path,
    width: int,
    height: int,
    maintain_aspect_ratio: bool,
    resample: str,
    output_format: Optional[str],
    original_stem: str = "",
):
    """Background task: resize an image and update the job store."""
    try:
        await job_store.update(job_id, status=JobStatus.PROCESSING)
        result = await image_resizer.resize(
            input_path=input_path,
            width=width,
            height=height,
            maintain_aspect_ratio=maintain_aspect_ratio,
            resample=resample,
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


@router.post(
    "/resize/image",
    response_model=JobResponse,
    summary="Resize an image to exact or aspect-ratio-preserving dimensions",
    description=(
        "Upload an image and specify target width × height. "
        "Set `maintain_aspect_ratio=true` to fit inside the box without distortion.\n\n"
        "**Resampling:** `lanczos` (best quality) · `bilinear` (faster) · `nearest` (pixel art)\n\n"
        "Returns a job object — poll `/api/status/{job_id}` until completed."
    ),
    responses={
        200: {"description": "Job created and queued"},
        400: {"description": "Bad request (format, dimensions, or resample)"},
        413: {"description": "File exceeds size limit"},
    },
)
async def resize_image(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Image file to resize"),
    width: int = Form(..., description="Target width in pixels (1–10 000)"),
    height: int = Form(..., description="Target height in pixels (1–10 000)"),
    maintain_aspect_ratio: str = Form("false", description="Preserve aspect ratio: true | false"),
    resample: str = Form("lanczos", description="Resampling filter: lanczos | bilinear | nearest"),
    output_format: str = Form(None, description="Output format: jpg | png | webp (default: keep source)"),
):
    # --- Validate file extension ---
    if not file.filename or not is_allowed_image(file.filename):
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported format. Allowed: {settings.image_extensions}",
        )

    # --- Validate dimensions ---
    if width <= 0 or width > 10_000 or height <= 0 or height > 10_000:
        raise HTTPException(
            status_code=400,
            detail="Width and height must be between 1 and 10 000 pixels.",
        )

    # --- Validate resample ---
    resample_lower = resample.lower()
    if resample_lower not in VALID_RESAMPLE:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown resample '{resample}'. Allowed: {sorted(VALID_RESAMPLE)}",
        )

    # --- Save upload ---
    input_path = await save_upload(file, settings.upload_dir)

    # --- Validate file size ---
    if input_path.stat().st_size > settings.max_file_size_bytes:
        cleanup_file(input_path)
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum: {settings.max_file_size_mb}MB",
        )

    # --- Create job ---
    job_id = uuid.uuid4().hex
    job = await job_store.create(
        job_id=job_id,
        media_type=MediaType.IMAGE.value,
        original_filename=file.filename,
        original_size=input_path.stat().st_size,
    )

    # --- Parse maintain_aspect_ratio ---
    keep_ratio = maintain_aspect_ratio.lower() in ("true", "1", "yes")

    # --- Enqueue background task ---
    background_tasks.add_task(
        _process_resize,
        job_id,
        input_path,
        width,
        height,
        keep_ratio,
        resample_lower,
        output_format if output_format else None,
        Path(file.filename).stem,
    )

    return _job_to_response(job)
