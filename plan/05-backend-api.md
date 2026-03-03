# Step 5 — Backend REST API Endpoints

## Objective

Wire up the compression services into REST endpoints with file upload handling, background task processing, job status polling, and file downloads.

---

## Tasks

### 5.1 `app/tasks/processor.py` — In-Memory Job Store & Background Runner

Manages compression jobs so the frontend can:
1. Submit a file → get a `job_id` immediately
2. Poll `GET /api/status/{job_id}` for progress
3. Download the result when complete

```python
import asyncio
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

@dataclass
class Job:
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

# Singleton
job_store = JobStore()
```

**Why in-memory?**
- No Redis/DB dependency for local use
- Jobs are ephemeral — user downloads and moves on
- Sufficient for single-user local app

### 5.2 `app/routers/compress.py` — API Endpoints

```
POST /api/compress/video    — Upload & compress a video
POST /api/compress/image    — Upload & compress an image
GET  /api/status/{job_id}   — Poll job status
GET  /api/download/{filename} — Download compressed file
GET  /api/jobs              — List recent jobs
DELETE /api/jobs/{job_id}   — Delete a job and its files
```

#### 5.2.1 Video Upload Endpoint

```python
@router.post("/compress/video", response_model=JobResponse)
async def compress_video(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    quality: str = Form("medium"),
    resolution: str = Form("original"),
    output_format: str = Form("mp4"),
):
    # 1. Validate file extension
    if not is_allowed_video(file.filename):
        raise HTTPException(400, f"Unsupported format. Allowed: {settings.video_extensions}")

    # 2. Validate file size (check Content-Length header)
    # (also enforced by streaming — see save_upload)

    # 3. Save upload to disk
    input_path = await save_upload(file, settings.upload_dir)

    # 4. Check file size after save
    if input_path.stat().st_size > settings.max_file_size_bytes:
        cleanup_file(input_path)
        raise HTTPException(413, f"File too large. Max: {settings.max_file_size_mb}MB")

    # 5. Create job
    job_id = uuid.uuid4().hex
    await job_store.create(
        job_id=job_id,
        media_type="video",
        original_filename=file.filename,
        original_size=input_path.stat().st_size,
    )

    # 6. Enqueue background compression
    background_tasks.add_task(
        _process_video, job_id, input_path, quality, resolution, output_format
    )

    # 7. Return immediately with job_id
    job = await job_store.get(job_id)
    return _job_to_response(job)
```

#### 5.2.2 Image Upload Endpoint

Same pattern as video, but calls `image_compressor.compress()`.

#### 5.2.3 Status Polling Endpoint

```python
@router.get("/status/{job_id}", response_model=JobResponse)
async def get_status(job_id: str):
    job = await job_store.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found")
    return _job_to_response(job)
```

#### 5.2.4 Download Endpoint

```python
@router.get("/download/{filename}")
async def download_file(filename: str):
    file_path = settings.output_dir / filename
    if not file_path.exists():
        raise HTTPException(404, "File not found")
    return FileResponse(
        path=file_path,
        filename=filename,
        media_type="application/octet-stream",
    )
```

#### 5.2.5 Background Task Runner

```python
async def _process_video(job_id, input_path, quality, resolution, output_format):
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
        cleanup_file(input_path)  # Remove the uploaded source
```

### 5.3 Update `app/models/schemas.py`

Add request/response models for compress endpoints:

```python
class CompressVideoRequest(BaseModel):
    quality: str = "medium"
    resolution: str = "original"
    output_format: str = "mp4"

class CompressImageRequest(BaseModel):
    quality: str = "medium"
    max_dimension: str = "original"
    output_format: str | None = None
    strip_metadata: bool = True

class JobListResponse(BaseModel):
    jobs: list[JobResponse]
    total: int
```

### 5.4 Register Router in `main.py`

Already done in step 2 — verify `compress` router is included.

---

## API Contract Summary

| Method | Path                     | Request                    | Response         |
| ------ | ------------------------ | -------------------------- | ---------------- |
| POST   | `/api/compress/video`    | `multipart/form-data`      | `JobResponse`    |
| POST   | `/api/compress/image`    | `multipart/form-data`      | `JobResponse`    |
| GET    | `/api/status/{job_id}`   | —                          | `JobResponse`    |
| GET    | `/api/download/{filename}` | —                        | Binary file      |
| GET    | `/api/jobs`              | —                          | `JobListResponse`|
| DELETE | `/api/jobs/{job_id}`     | —                          | `204 No Content` |
| GET    | `/api/health`            | —                          | `HealthResponse` |

---

## Acceptance Criteria

- [ ] `POST /api/compress/video` accepts file upload and returns `job_id` within 1s
- [ ] `POST /api/compress/image` accepts file upload and returns `job_id` within 1s
- [ ] `GET /api/status/{job_id}` transitions through `pending → processing → completed`
- [ ] `GET /api/download/{filename}` returns the compressed file with correct MIME type
- [ ] Invalid file extensions return `400 Bad Request`
- [ ] Files exceeding `MAX_FILE_SIZE_MB` return `413 Payload Too Large`
- [ ] Source files are cleaned up after compression completes
- [ ] Swagger UI at `/api/docs` shows all endpoints with correct schemas

---

## Files Created / Modified

| File                                | Action   | Purpose                               |
| ----------------------------------- | -------- | ------------------------------------- |
| `backend/app/tasks/processor.py`    | CREATE   | Job store and background task logic   |
| `backend/app/routers/compress.py`   | CREATE   | REST endpoints for compress/download  |
| `backend/app/models/schemas.py`     | MODIFY   | Add request/response models           |
