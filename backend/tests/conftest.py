import subprocess

import pytest
from httpx import ASGITransport, AsyncClient
from pathlib import Path
from PIL import Image

from app.main import create_app


@pytest.fixture
def app():
    """Create a fresh FastAPI app for each test."""
    return create_app()


@pytest.fixture
async def client(app):
    """Async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def sample_image(tmp_path) -> Path:
    """Create a tiny test PNG image."""
    img = Image.new("RGB", (100, 100), color="red")
    path = tmp_path / "test.png"
    img.save(path)
    return path


@pytest.fixture
def sample_video(tmp_path) -> Path:
    """
    Create a tiny test video using FFmpeg.
    Generates 1 second of black video with silence.
    """
    path = tmp_path / "test.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", "color=black:size=320x240:duration=1",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", "1",
            "-c:v", "libx264", "-preset", "ultrafast",
            "-c:a", "aac",
            str(path),
        ],
        check=True,
        capture_output=True,
    )
    return path
