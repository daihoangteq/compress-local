import shutil

from fastapi import APIRouter

from app.models.schemas import HealthResponse

router = APIRouter(tags=["health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    responses={
        200: {"description": "Service is up; `ffmpeg` indicates whether FFmpeg is on PATH."},
    },
)
async def health_check():
    """Check if the server is running and FFmpeg is available."""
    ffmpeg_available = shutil.which("ffmpeg") is not None
    return {
        "status": "ok",
        "ffmpeg": ffmpeg_available,
    }
