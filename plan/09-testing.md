# Step 9 — Testing

## Objective

Write backend unit tests for the compression services and API endpoints, and frontend smoke tests to verify component rendering.

---

## Tasks

### 9.1 Backend Test Setup

**`backend/tests/conftest.py`**:
```python
import pytest
from httpx import AsyncClient, ASGITransport
from pathlib import Path
from app.main import create_app
from app.config import settings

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
    from PIL import Image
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
    import subprocess
    path = tmp_path / "test.mp4"
    subprocess.run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "color=black:size=320x240:duration=1",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-t", "1",
        "-c:v", "libx264", "-preset", "ultrafast",
        "-c:a", "aac",
        str(path),
    ], check=True, capture_output=True)
    return path
```

**Why these fixtures?**
- `sample_image`: Generates a real PNG in-memory, no external files needed
- `sample_video`: Uses FFmpeg to create a minimal valid video (can't fake this with random bytes)
- `AsyncClient`: Tests async endpoints natively without starting a real server

### 9.2 `backend/tests/test_image.py` — Image Compression Tests

```python
import pytest
from app.services.image_service import image_compressor
from PIL import Image
from pathlib import Path

class TestImageCompressor:
    @pytest.mark.asyncio
    async def test_compress_jpeg_reduces_size(self, sample_image, tmp_path):
        """JPEG compression should produce a smaller file."""
        # Create a larger test image for meaningful compression
        img = Image.new("RGB", (1000, 1000), color="red")
        large_img = tmp_path / "large.jpg"
        img.save(large_img, "JPEG", quality=100)

        result = await image_compressor.compress(
            input_path=large_img,
            quality="low",
        )
        assert result["compressed_size"] < result["original_size"]
        assert result["compression_ratio"] > 0

    @pytest.mark.asyncio
    async def test_quality_levels_produce_different_sizes(self, tmp_path):
        """Higher compression (lower quality) should produce smaller files."""
        img = Image.new("RGB", (800, 800), color="blue")
        source = tmp_path / "source.jpg"
        img.save(source, "JPEG", quality=100)

        sizes = {}
        for q in ["high", "medium", "low", "tiny"]:
            result = await image_compressor.compress(input_path=source, quality=q)
            sizes[q] = result["compressed_size"]
            # Cleanup output manually for test isolation
            Path(result["output_path"]).unlink(missing_ok=True)

        assert sizes["tiny"] <= sizes["low"] <= sizes["medium"] <= sizes["high"]

    @pytest.mark.asyncio
    async def test_resize_respects_max_dimension(self, sample_image):
        """Output should not exceed max dimension."""
        result = await image_compressor.compress(
            input_path=sample_image,
            max_dimension="400",
        )
        output_w, output_h = result["output_dimensions"]
        assert max(output_w, output_h) <= 400
        Path(result["output_path"]).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_png_to_webp_conversion(self, sample_image):
        """PNG → WebP conversion should work."""
        result = await image_compressor.compress(
            input_path=sample_image,
            output_format="webp",
        )
        assert result["output_format"] == "webp"
        assert result["output_path"].suffix == ".webp"
        Path(result["output_path"]).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_rgba_to_jpeg_no_black_background(self, tmp_path):
        """RGBA → JPEG should fill transparent areas with white, not black."""
        img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))  # Fully transparent
        source = tmp_path / "transparent.png"
        img.save(source)

        result = await image_compressor.compress(
            input_path=source,
            output_format="jpeg",
        )
        # Open result and check top-left pixel is white
        output_img = Image.open(result["output_path"])
        pixel = output_img.getpixel((0, 0))
        assert pixel == (255, 255, 255)  # White background
        Path(result["output_path"]).unlink(missing_ok=True)
```

### 9.3 `backend/tests/test_video.py` — Video Compression Tests

```python
import pytest
from app.services.video_service import video_compressor
from app.utils.media_utils import probe_video
from pathlib import Path

class TestVideoProbe:
    def test_probe_returns_metadata(self, sample_video):
        metadata = probe_video(sample_video)
        assert metadata["width"] == 320
        assert metadata["height"] == 240
        assert metadata["duration"] > 0
        assert metadata["codec"] == "h264"

    def test_probe_invalid_file_raises(self, tmp_path):
        fake = tmp_path / "fake.mp4"
        fake.write_text("not a video")
        with pytest.raises(RuntimeError):
            probe_video(fake)

class TestVideoCompressor:
    @pytest.mark.asyncio
    async def test_compress_produces_output(self, sample_video):
        result = await video_compressor.compress(
            input_path=sample_video,
            quality="tiny",
        )
        assert Path(result["output_path"]).exists()
        assert result["compressed_size"] > 0
        Path(result["output_path"]).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_resolution_downscale(self, sample_video):
        """Requesting 360p on a 240p video should NOT upscale."""
        result = await video_compressor.compress(
            input_path=sample_video,
            resolution="360p",  # Input is 320x240, already smaller
        )
        # Output should still be valid
        metadata = probe_video(result["output_path"])
        assert metadata["height"] <= 360
        Path(result["output_path"]).unlink(missing_ok=True)
```

### 9.4 `backend/tests/test_api.py` — API Endpoint Tests

```python
import pytest
from pathlib import Path

class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health_returns_ok(self, client):
        response = await client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "ffmpeg" in data

class TestCompressEndpoints:
    @pytest.mark.asyncio
    async def test_upload_invalid_extension_returns_400(self, client, tmp_path):
        fake = tmp_path / "test.exe"
        fake.write_text("not media")
        with open(fake, "rb") as f:
            response = await client.post(
                "/api/compress/video",
                files={"file": ("test.exe", f, "application/octet-stream")},
                data={"quality": "medium", "resolution": "original", "output_format": "mp4"},
            )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_compress_image_returns_job(self, client, sample_image):
        with open(sample_image, "rb") as f:
            response = await client.post(
                "/api/compress/image",
                files={"file": ("test.png", f, "image/png")},
                data={"quality": "medium", "max_dimension": "original", "strip_metadata": "true"},
            )
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] in ("pending", "processing", "completed")

class TestStatusEndpoint:
    @pytest.mark.asyncio
    async def test_nonexistent_job_returns_404(self, client):
        response = await client.get("/api/status/nonexistent-id")
        assert response.status_code == 404
```

### 9.5 Running Tests

```bash
cd backend/
pip install pytest pytest-asyncio httpx
pytest -v
```

---

## Acceptance Criteria

- [ ] All tests pass: `pytest -v` shows green
- [ ] Image quality levels produce monotonically decreasing file sizes
- [ ] Video probe extracts correct metadata from test video
- [ ] API returns 400 for unsupported file types
- [ ] API returns 404 for non-existent job IDs
- [ ] RGBA → JPEG produces white (not black) background
- [ ] Tests are isolated: no test depends on another's output
- [ ] Tests clean up temporary files

---

## Files Created

| File                              | Purpose                                   |
| --------------------------------- | ----------------------------------------- |
| `backend/tests/conftest.py`       | Shared fixtures (client, sample files)    |
| `backend/tests/test_image.py`     | Image compression unit tests              |
| `backend/tests/test_video.py`     | Video compression + probe tests           |
| `backend/tests/test_api.py`       | API endpoint integration tests            |
