# Step 3 — Backend Router: `convert.py`

## Goal

Create `backend/app/routers/convert.py` with a `POST /api/convert/webp` endpoint
that accepts a multipart form upload + conversion parameters, creates a job in the
shared `JobStore`, and enqueues the conversion as a FastAPI background task.

---

## File to create

**`backend/app/routers/convert.py`**

---

## Endpoint specification

| Method | Path                 | Content-Type          | Auth | Response           |
|--------|----------------------|-----------------------|------|--------------------|
| POST   | `/api/convert/webp`  | `multipart/form-data` | None | `JobResponse` (200) |

### Form fields

| Field                | Type      | Required | Default    | Constraints            | Description                                     |
|----------------------|-----------|----------|------------|------------------------|-------------------------------------------------|
| `file`               | UploadFile| yes      | —          | see allowed formats    | Source image file                               |
| `quality`            | int       | no       | `80`       | 0 ≤ x ≤ 100            | Lossy quality level (ignored if lossless=true)  |
| `lossless`           | str       | no       | `"false"`  | `"true"` / `"false"`   | Enable lossless WebP encoding                   |
| `strip_metadata`     | str       | no       | `"true"`   | `"true"` / `"false"`   | Strip EXIF/XMP metadata                         |
| `preserve_animation` | str       | no       | `"true"`   | `"true"` / `"false"`   | Produce animated WebP from animated GIF          |

### Allowed input formats

`jpg`, `jpeg`, `png`, `gif`, `bmp`, `tiff`, `tif`, `webp`

> Re-converting an already-webp file is intentionally allowed (e.g., to change
> lossy ↔ lossless or strip metadata from an existing WebP).

### Response

Same `JobResponse` schema used by compress and resize endpoints — allows polling
with `/api/status/{job_id}` and downloading via `/api/download/{filename}`.

### Error responses

| HTTP Code | Condition                                              |
|-----------|--------------------------------------------------------|
| 400       | Unsupported file format                                |
| 400       | `quality` not in range 0–100                           |
| 413       | File exceeds `settings.max_file_size_mb`               |

---

## Full implementation

```python
import uuid
from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, Form, HTTPException, UploadFile

from app.config import settings
from app.models.schemas import JobResponse, MediaType
from app.services.webp_service import webp_converter
from app.tasks.processor import JobStatus, job_store
from app.utils.file_utils import cleanup_file, is_allowed_image, save_upload

router = APIRouter(tags=["convert"])

# Formats accepted by this endpoint
ALLOWED_EXTENSIONS: frozenset = frozenset(
    {"jpg", "jpeg", "png", "gif", "bmp", "tiff", "tif", "webp"}
)


# ─── Helper ────────────────────────────────────────────────────────────────────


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


# ─── Background task ───────────────────────────────────────────────────────────


async def _process_webp_conversion(
    job_id: str,
    input_path: Path,
    quality: int,
    lossless: bool,
    strip_metadata: bool,
    preserve_animation: bool,
    original_stem: str,
) -> None:
    """Background task: convert image to WebP and update the job store."""
    try:
        await job_store.update(job_id, status=JobStatus.PROCESSING)
        result = await webp_converter.convert(
            input_path=input_path,
            quality=quality,
            lossless=lossless,
            strip_metadata=strip_metadata,
            preserve_animation=preserve_animation,
            original_stem=original_stem,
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


# ─── Endpoint ─────────────────────────────────────────────────────────────────


@router.post(
    "/webp",
    response_model=JobResponse,
    summary="Convert image to WebP",
    description=(
        "Upload any supported image (JPEG, PNG, GIF, BMP, TIFF, WebP) and convert "
        "it to WebP format. Supports lossy, lossless, metadata stripping, and "
        "animated WebP from animated GIF inputs."
    ),
)
async def convert_to_webp(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(..., description="Source image file"),
    quality: int = Form(80, ge=0, le=100, description="Lossy quality 0–100"),
    lossless: str = Form("false", description="Use lossless encoding"),
    strip_metadata: str = Form("true", description="Strip EXIF/XMP metadata"),
    preserve_animation: str = Form("true", description="Keep animation from GIF"),
) -> JobResponse:
    # 1. Validate file format
    ext = Path(file.filename or "").suffix.lstrip(".").lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '.{ext}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    # 2. Validate quality range (Pydantic Form ge/le handles this, explicit for clarity)
    if not (0 <= quality <= 100):
        raise HTTPException(
            status_code=400,
            detail="quality must be between 0 and 100",
        )

    # 3. Parse boolean form strings
    lossless_bool = lossless.strip().lower() == "true"
    strip_bool = strip_metadata.strip().lower() == "true"
    animation_bool = preserve_animation.strip().lower() == "true"

    # 4. Save uploaded file to uploads dir; raises 413 if over limit
    input_path = await save_upload(file)

    # 5. Create job record
    job_id = str(uuid.uuid4())
    original_stem = Path(file.filename or "image").stem
    await job_store.create(
        job_id=job_id,
        media_type=MediaType.IMAGE,
        original_filename=file.filename or "image",
        original_size=input_path.stat().st_size,
    )

    # 6. Enqueue background task
    background_tasks.add_task(
        _process_webp_conversion,
        job_id=job_id,
        input_path=input_path,
        quality=quality,
        lossless=lossless_bool,
        strip_metadata=strip_bool,
        preserve_animation=animation_bool,
        original_stem=original_stem,
    )

    job = await job_store.get(job_id)
    return JobResponse(**_job_to_response(job))
```

---

## Design notes

### Boolean form fields as strings

FastAPI's `Form()` does not auto-coerce `"true"` → `True` for `bool` typed form
fields in multipart requests (it treats `"false"` as truthy since it's a non-empty
string). The same `.strip().lower() == "true"` pattern used in `resize.py` is applied
here for consistency.

### `save_upload` file-size enforcement

`save_upload` (from `utils/file_utils.py`) reads the upload stream and raises an
`HTTPException(413)` if the file exceeds `settings.max_file_size_mb`. No additional
size check is needed in the router.

### Job lifecycle

```
POST /api/convert/webp
  → job created (PENDING)
  → background task enqueued
  → JobResponse returned immediately

Background task:
  → status → PROCESSING
  → webp_converter.convert() runs
  → status → COMPLETED (or FAILED)

Client:
  → polls GET /api/status/{job_id}
  → on COMPLETED, GET /api/download/{filename}
```

### Tag

The router uses the `"convert"` tag so it appears in a separate section in the
OpenAPI / Swagger UI, distinct from `"compress"` and `"resize"`.
