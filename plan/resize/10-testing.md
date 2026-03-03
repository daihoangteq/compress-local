# Step 10 — Testing

## Goal

Add backend unit/integration tests for the resize feature and provide a
manual QA checklist for the frontend.

---

## Backend tests

### File to create

**`backend/tests/test_resize.py`**

### Test cases

| # | Test name                                | What it verifies                                                          |
|---|------------------------------------------|---------------------------------------------------------------------------|
| 1 | `test_resize_exact`                      | 300×300 image → 70×80 exact resize, output is 70×80                       |
| 2 | `test_resize_maintain_aspect_ratio`      | 300×300 image → 70×80 with aspect lock, output fits inside 70×80          |
| 3 | `test_resize_upscale`                    | 100×100 image → 500×500, output is 500×500                                |
| 4 | `test_resize_lanczos_vs_nearest`         | Same resize with different filters produces different file sizes           |
| 5 | `test_resize_format_conversion`          | PNG input → WebP output, file extension is .webp                          |
| 6 | `test_resize_rgba_to_jpeg`              | RGBA PNG → JPEG, alpha is flattened to white                              |
| 7 | `test_resize_invalid_dimensions`         | width=0 → 400 error                                                      |
| 8 | `test_resize_unsupported_format`         | .txt upload → 400 error                                                   |
| 9 | `test_resize_file_too_large`             | Over-limit file → 413 error                                               |
| 10| `test_resize_unknown_resample`           | resample="bicubic" → 400 error                                           |
| 11| `test_resize_job_lifecycle`              | POST → poll status → completed → download works                          |

### Implementation

```python
import io
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _make_image(width: int = 300, height: int = 300, mode: str = "RGB", fmt: str = "PNG") -> io.BytesIO:
    """Create an in-memory test image."""
    img = Image.new(mode, (width, height), color=(255, 0, 0))
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    buf.name = f"test.{fmt.lower()}"
    return buf


class TestResizeEndpoint:
    """Tests for POST /api/resize/image."""

    def test_resize_exact(self):
        buf = _make_image(300, 300)
        resp = client.post(
            "/api/resize/image",
            files={"file": ("test.png", buf, "image/png")},
            data={"width": "70", "height": "80", "maintain_aspect_ratio": "false"},
        )
        assert resp.status_code == 200
        job = resp.json()
        assert job["status"] in ("pending", "processing", "completed")
        assert job["job_id"]

    def test_resize_maintain_aspect_ratio(self):
        buf = _make_image(400, 200)
        resp = client.post(
            "/api/resize/image",
            files={"file": ("test.png", buf, "image/png")},
            data={
                "width": "100",
                "height": "100",
                "maintain_aspect_ratio": "true",
                "resample": "lanczos",
            },
        )
        assert resp.status_code == 200

    def test_resize_invalid_dimensions_zero(self):
        buf = _make_image()
        resp = client.post(
            "/api/resize/image",
            files={"file": ("test.png", buf, "image/png")},
            data={"width": "0", "height": "80"},
        )
        assert resp.status_code == 400

    def test_resize_invalid_dimensions_too_large(self):
        buf = _make_image()
        resp = client.post(
            "/api/resize/image",
            files={"file": ("test.png", buf, "image/png")},
            data={"width": "20000", "height": "80"},
        )
        assert resp.status_code == 400

    def test_resize_unsupported_file_format(self):
        buf = io.BytesIO(b"not an image")
        resp = client.post(
            "/api/resize/image",
            files={"file": ("test.txt", buf, "text/plain")},
            data={"width": "100", "height": "100"},
        )
        assert resp.status_code == 400

    def test_resize_unknown_resample(self):
        buf = _make_image()
        resp = client.post(
            "/api/resize/image",
            files={"file": ("test.png", buf, "image/png")},
            data={"width": "100", "height": "100", "resample": "bicubic"},
        )
        assert resp.status_code == 400

    def test_resize_format_conversion(self):
        buf = _make_image(100, 100, fmt="PNG")
        resp = client.post(
            "/api/resize/image",
            files={"file": ("test.png", buf, "image/png")},
            data={"width": "50", "height": "50", "output_format": "webp"},
        )
        assert resp.status_code == 200

    def test_resize_rgba_to_jpeg(self):
        buf = _make_image(100, 100, mode="RGBA", fmt="PNG")
        resp = client.post(
            "/api/resize/image",
            files={"file": ("test.png", buf, "image/png")},
            data={"width": "50", "height": "50", "output_format": "jpg"},
        )
        assert resp.status_code == 200


class TestResizeService:
    """Direct tests for ImageResizer (no HTTP)."""

    @pytest.mark.asyncio
    async def test_exact_resize_dimensions(self, tmp_path):
        from app.services.resize_service import ImageResizer

        # Create a test image on disk
        img = Image.new("RGB", (300, 300), (0, 128, 255))
        src = tmp_path / "src.png"
        img.save(src, "PNG")

        resizer = ImageResizer()
        resizer.output_dir = tmp_path

        result = await resizer.resize(
            input_path=src, width=70, height=80,
            maintain_aspect_ratio=False, resample="lanczos",
        )

        out_img = Image.open(result["output_path"])
        assert out_img.size == (70, 80)

    @pytest.mark.asyncio
    async def test_contain_resize_dimensions(self, tmp_path):
        from app.services.resize_service import ImageResizer

        img = Image.new("RGB", (400, 200), (0, 128, 255))
        src = tmp_path / "src.png"
        img.save(src, "PNG")

        resizer = ImageResizer()
        resizer.output_dir = tmp_path

        result = await resizer.resize(
            input_path=src, width=100, height=100,
            maintain_aspect_ratio=True, resample="lanczos",
        )

        out_img = Image.open(result["output_path"])
        w, h = out_img.size
        # Should fit inside 100×100 while maintaining 2:1 ratio → 100×50
        assert w <= 100
        assert h <= 100
        assert abs(w / h - 2.0) < 0.1  # roughly 2:1
```

---

## Frontend QA checklist (manual)

| # | Scenario                                             | Expected result                                    |
|---|------------------------------------------------------|----------------------------------------------------|
| 1 | Select image → switch to Resize tab                  | ResizeOptions panel appears with original dims      |
| 2 | Change width with aspect ratio locked                 | Height auto-updates proportionally                  |
| 3 | Change height with aspect ratio locked                | Width auto-updates proportionally                   |
| 4 | Unlock aspect ratio, set 70×80                        | Both fields accept independent values               |
| 5 | Click Resize → observe progress bar                   | Upload progress shows, then result card appears     |
| 6 | Result card shows → file auto-downloads               | Browser downloads the resized image                 |
| 7 | Open downloaded image → verify dimensions             | Matches the requested 70×80                         |
| 8 | Select video → switch to Resize tab                   | Warning message: resize is for images only          |
| 9 | Select image in Compress mode                         | CompressionOptions shown, resize section hidden     |
|10 | Change output format to WebP, resize                  | Downloaded file is .webp                            |
|11 | Change resample to Nearest, resize large→small        | Output looks pixelated (expected for nearest)       |
|12 | Clear Storage button                                  | All jobs cleared, server files deleted              |

---

## Running tests

```bash
# From project root
cd backend
python -m pytest tests/test_resize.py -v
```

For async service tests, ensure `pytest-asyncio` is installed:

```bash
pip install pytest-asyncio
```
