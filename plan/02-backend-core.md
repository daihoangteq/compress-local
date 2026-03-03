# Step 2 — Backend Core (FastAPI App, Config, CORS, Health)

## Objective

Create a runnable FastAPI application with proper configuration management, CORS middleware (so the Vite dev server can talk to it), and a health-check endpoint to verify the server is alive.

---

## Tasks

### 2.1 `app/config.py` — Centralized Configuration

Use `pydantic-settings` to load configuration from `.env` with strong typing.

```python
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True

    upload_dir: Path = Path("./media/uploads")
    output_dir: Path = Path("./media/outputs")

    max_file_size_mb: int = 500
    allowed_video_extensions: str = ".mp4,.mov,.avi,.mkv,.webm,.flv"
    allowed_image_extensions: str = ".jpg,.jpeg,.png,.webp,.gif,.bmp,.tiff"

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def video_extensions(self) -> list[str]:
        return [e.strip() for e in self.allowed_video_extensions.split(",")]

    @property
    def image_extensions(self) -> list[str]:
        return [e.strip() for e in self.allowed_image_extensions.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
```

**Key decisions:**
- Singleton pattern via module-level `settings` object
- `Path` type for directory fields so they work with `pathlib` APIs
- Extension lists parsed from comma-separated strings

### 2.2 `app/main.py` — FastAPI Application Factory

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import health, compress

def create_app() -> FastAPI:
    app = FastAPI(
        title="TinyMedia API",
        description="Compress videos and images locally",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
    )

    # CORS — allow Vite dev server
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:51111", "http://127.0.0.1:51111"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Ensure media directories exist
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.output_dir.mkdir(parents=True, exist_ok=True)

    # Register routers
    app.include_router(health.router, prefix="/api")
    app.include_router(compress.router, prefix="/api")

    return app

app = create_app()
```

**Key decisions:**
- Application factory pattern for testability (can call `create_app()` in tests)
- CORS restricted to `localhost:51111` (Vite default) — not `*`
- Media directories auto-created on startup
- All routes prefixed with `/api`

### 2.3 `app/routers/health.py` — Health Check

```python
from fastapi import APIRouter
import shutil

router = APIRouter(tags=["health"])

@router.get("/health")
async def health_check():
    # Check FFmpeg availability
    ffmpeg_available = shutil.which("ffmpeg") is not None
    return {
        "status": "ok",
        "ffmpeg": ffmpeg_available,
    }
```

**Why:** Gives the frontend (and developer) a single endpoint to verify:
- Server is running
- FFmpeg is installed and reachable via `$PATH`

### 2.4 `app/models/schemas.py` — Pydantic Models (initial)

Define shared response schemas:

```python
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
    job_id: str
    status: JobStatus
    media_type: MediaType
    original_filename: str
    original_size: int
    compressed_size: int | None = None
    compression_ratio: float | None = None
    download_url: str | None = None
    error: str | None = None

class HealthResponse(BaseModel):
    status: str
    ffmpeg: bool
```

### 2.5 Run the Server

```bash
cd backend/
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Verify: `curl http://localhost:8000/api/health` → `{"status":"ok","ffmpeg":true}`

---

## Acceptance Criteria

- [ ] `uvicorn app.main:app --reload` starts without errors
- [ ] `GET /api/health` returns `200` with `{"status": "ok", "ffmpeg": true}`
- [ ] `GET /api/docs` shows Swagger UI
- [ ] CORS headers present when called from `localhost:51111`
- [ ] `media/uploads/` and `media/outputs/` created automatically
- [ ] Settings load from `.env` file (or defaults if absent)

---

## Files Created / Modified

| File                          | Action   | Purpose                              |
| ----------------------------- | -------- | ------------------------------------ |
| `backend/app/config.py`       | CREATE   | Pydantic settings with env loading   |
| `backend/app/main.py`         | CREATE   | FastAPI app factory + CORS + startup |
| `backend/app/routers/health.py` | CREATE | Health check endpoint                |
| `backend/app/models/schemas.py` | CREATE | Shared Pydantic response models      |
