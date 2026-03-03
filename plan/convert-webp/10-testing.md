# Step 10 — Testing

## Goal

Add backend unit / integration tests for the WebP conversion feature and provide
a manual QA checklist for verifying the frontend end-to-end.

---

## Backend tests

### File to create

**`backend/tests/test_webp.py`**

---

### Test cases

| # | Test name                                   | What it verifies                                                               |
|---|---------------------------------------------|--------------------------------------------------------------------------------|
| 1 | `test_convert_jpeg_to_webp`                 | JPEG input → output is valid WebP; file extension is `.webp`                   |
| 2 | `test_convert_png_to_webp`                  | PNG input → output is WebP; transparency preserved if RGBA                     |
| 3 | `test_convert_png_rgba_preserves_alpha`     | RGBA PNG → WebP still has mode RGBA (not flattened to RGB)                     |
| 4 | `test_convert_lossless_flag`                | Lossless output is larger than lossy at quality=50 for same source             |
| 5 | `test_convert_quality_affects_size`         | quality=10 output is smaller than quality=90 for the same lossy source         |
| 6 | `test_convert_strip_metadata_removes_exif`  | Source JPEG with EXIF → strip_metadata=True → output has no EXIF               |
| 7 | `test_convert_gif_static_first_frame_only`  | Animated GIF + preserve_animation=False → single-frame WebP                   |
| 8 | `test_convert_gif_animated_webp`            | Animated GIF + preserve_animation=True → animated WebP (n_frames > 1)         |
| 9 | `test_convert_unsupported_format`           | `.txt` upload → 400 error                                                      |
| 10| `test_convert_quality_out_of_range_low`     | quality=-1 → 422 (FastAPI Form validation)                                     |
| 11| `test_convert_quality_out_of_range_high`    | quality=101 → 422                                                              |
| 12| `test_convert_file_too_large`               | File exceeding `MAX_FILE_SIZE_MB` → 413                                        |
| 13| `test_convert_job_lifecycle`                | POST → PENDING → poll → COMPLETED → download URL is valid `.webp`              |
| 14| `test_convert_bmp_to_webp`                  | BMP input (no alpha) → output is WebP in RGB mode                              |

---

### Implementation

```python
import io
import time
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


# ── Helpers ───────────────────────────────────────────────────────────────────


def _make_image(
    width: int = 200,
    height: int = 150,
    mode: str = "RGB",
    fmt: str = "JPEG",
    filename: str | None = None,
) -> tuple[bytes, str]:
    """Return (bytes, filename) for an in-memory test image."""
    img = Image.new(mode, (width, height), color=(120, 80, 40))
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    buf.seek(0)
    name = filename or f"test.{fmt.lower().replace('jpeg', 'jpg')}"
    return buf.read(), name


def _make_gif(frames: int = 3, width: int = 50, height: int = 50) -> tuple[bytes, str]:
    """Return animated GIF bytes and filename."""
    frame_list = [
        Image.new("P", (width, height), color=i * 30)
        for i in range(frames)
    ]
    buf = io.BytesIO()
    frame_list[0].save(
        buf,
        format="GIF",
        save_all=True,
        append_images=frame_list[1:],
        loop=0,
        duration=100,
    )
    buf.seek(0)
    return buf.read(), "animated.gif"


def _post_convert(
    file_bytes: bytes,
    filename: str,
    mime: str = "image/jpeg",
    **form_fields,
) -> dict:
    """POST to /api/convert/webp and return JSON."""
    resp = client.post(
        "/api/convert/webp",
        files={"file": (filename, io.BytesIO(file_bytes), mime)},
        data=form_fields,
    )
    return resp


# ── Tests ─────────────────────────────────────────────────────────────────────


class TestConvertWebpEndpoint:
    """Integration tests for POST /api/convert/webp."""

    def test_convert_jpeg_to_webp(self):
        data, name = _make_image(fmt="JPEG")
        resp = _post_convert(data, name, "image/jpeg")
        assert resp.status_code == 200
        body = resp.json()
        assert body["job_id"]
        assert body["status"] in ("pending", "processing", "completed")
        assert body["media_type"] == "image"

    def test_convert_png_to_webp(self):
        data, name = _make_image(fmt="PNG")
        resp = _post_convert(data, name, "image/png")
        assert resp.status_code == 200

    def test_convert_unsupported_format(self):
        resp = _post_convert(b"not-an-image", "file.txt", "text/plain")
        assert resp.status_code == 400
        assert "Unsupported" in resp.json()["detail"]

    def test_convert_quality_out_of_range_low(self):
        data, name = _make_image()
        resp = _post_convert(data, name, quality="-1")
        # FastAPI Form(ge=0) should reject this
        assert resp.status_code in (400, 422)

    def test_convert_quality_out_of_range_high(self):
        data, name = _make_image()
        resp = _post_convert(data, name, quality="101")
        assert resp.status_code in (400, 422)

    def test_convert_job_lifecycle(self):
        """Full job lifecycle: submit → poll → completed."""
        data, name = _make_image()
        resp = _post_convert(data, name)
        assert resp.status_code == 200
        job_id = resp.json()["job_id"]

        # Poll until done (max 10 seconds)
        final_job = None
        for _ in range(20):
            time.sleep(0.5)
            status_resp = client.get(f"/api/status/{job_id}")
            assert status_resp.status_code == 200
            job = status_resp.json()
            if job["status"] in ("completed", "failed"):
                final_job = job
                break

        assert final_job is not None, "Job did not complete within 10s"
        assert final_job["status"] == "completed"
        assert final_job["download_url"] is not None
        assert final_job["download_url"].endswith(".webp")


class TestWebpService:
    """Unit tests for WebpConverter (service layer)."""

    def test_convert_lossless_larger_than_lossy(self, tmp_path):
        from app.services.webp_service import WebpConverter
        import unittest.mock as mock

        svc = WebpConverter.__new__(WebpConverter)
        svc.output_dir = str(tmp_path)

        # Create a source PNG
        src = tmp_path / "src.png"
        Image.new("RGB", (400, 300), color=(200, 100, 50)).save(src, format="PNG")

        lossy = svc._convert_sync(src, quality=50, lossless=False,
                                   strip_metadata=False, preserve_animation=False,
                                   original_stem="test")
        lossless = svc._convert_sync(src, quality=100, lossless=True,
                                      strip_metadata=False, preserve_animation=False,
                                      original_stem="test2")
        assert lossless["compressed_size"] > lossy["compressed_size"]

    def test_convert_rgba_preserves_alpha(self, tmp_path):
        from app.services.webp_service import WebpConverter

        svc = WebpConverter.__new__(WebpConverter)
        svc.output_dir = str(tmp_path)

        src = tmp_path / "rgba.png"
        Image.new("RGBA", (100, 100), color=(0, 0, 0, 128)).save(src, format="PNG")

        result = svc._convert_sync(src, quality=80, lossless=False,
                                    strip_metadata=False, preserve_animation=False,
                                    original_stem="rgba_test")
        out_img = Image.open(result["output_path"])
        assert out_img.mode == "RGBA", "Alpha channel should be preserved"

    def test_convert_gif_animated_webp(self, tmp_path):
        from app.services.webp_service import WebpConverter

        svc = WebpConverter.__new__(WebpConverter)
        svc.output_dir = str(tmp_path)

        # Build a tiny 3-frame GIF
        frames = [Image.new("P", (50, 50), color=i * 40) for i in range(3)]
        src = tmp_path / "anim.gif"
        frames[0].save(src, format="GIF", save_all=True,
                       append_images=frames[1:], loop=0, duration=100)

        result = svc._convert_sync(src, quality=80, lossless=False,
                                    strip_metadata=False, preserve_animation=True,
                                    original_stem="gif_test")
        assert result["is_animated"] is True
        out_img = Image.open(result["output_path"])
        assert hasattr(out_img, "n_frames") and out_img.n_frames == 3

    def test_convert_gif_first_frame_only(self, tmp_path):
        from app.services.webp_service import WebpConverter

        svc = WebpConverter.__new__(WebpConverter)
        svc.output_dir = str(tmp_path)

        frames = [Image.new("P", (50, 50), color=i * 40) for i in range(3)]
        src = tmp_path / "anim2.gif"
        frames[0].save(src, format="GIF", save_all=True,
                       append_images=frames[1:], loop=0, duration=100)

        result = svc._convert_sync(src, quality=80, lossless=False,
                                    strip_metadata=False, preserve_animation=False,
                                    original_stem="gif_static")
        assert result["is_animated"] is False
```

---

## Frontend QA checklist

Perform these manual checks after wiring up the frontend (Step 9):

### Basic conversion flow

- [ ] Upload a JPEG → click **Convert to WebP** → result card appears → file auto-downloads with `.webp` extension
- [ ] Upload a PNG → same flow → downloaded file opens correctly in an image viewer

### Quality slider

- [ ] Drag quality to `10` → Convert → file is noticeably smaller than at `90`
- [ ] Drag quality to `100` (lossy) → Convert → result is the largest lossy output
- [ ] Slider is **disabled** (greyed out) when Lossless is checked

### Lossless mode

- [ ] Check **Lossless** → Convert → downloaded WebP is larger than lossy q=80 for the same source

### Strip metadata

- [ ] Upload a JPEG with GPS/EXIF data → strip enabled → verify with ExifTool: output has no EXIF
- [ ] Disable strip → Convert → some metadata appears in output (confirm with ExifTool)

### Animated GIF

- [ ] Upload a multi-frame GIF → **Preserve animation** toggle is **visible**
- [ ] Preserve animation **on** → output opens in browser as animated WebP
- [ ] Preserve animation **off** → output is a static single-frame WebP

### Error states

- [ ] Upload a `.pdf` in webp mode → error message shown (or 400 from server)
- [ ] Upload a video file in webp mode → hint message "WebP conversion is for images only"

### Progress

- [ ] Upload a large PNG (>5 MB) → upload progress bar is visible during upload
- [ ] After upload, spinner or "Converting…" state while job is processing

### Job history

- [ ] Multiple conversions appear in the job list
- [ ] Each `ResultCard` shows original → compressed size and ratio
- [ ] Remove (×) button on a card removes it from the list
- [ ] **Clear all** button removes all WebP jobs

---

## Running backend tests

```bash
# From the project root (venv active)
cd backend
pytest tests/test_webp.py -v
```

Expected output (all green):

```
tests/test_webp.py::TestConvertWebpEndpoint::test_convert_jpeg_to_webp     PASSED
tests/test_webp.py::TestConvertWebpEndpoint::test_convert_png_to_webp      PASSED
tests/test_webp.py::TestConvertWebpEndpoint::test_convert_unsupported_format PASSED
tests/test_webp.py::TestConvertWebpEndpoint::test_convert_quality_out_of_range_low PASSED
tests/test_webp.py::TestConvertWebpEndpoint::test_convert_quality_out_of_range_high PASSED
tests/test_webp.py::TestConvertWebpEndpoint::test_convert_job_lifecycle    PASSED
tests/test_webp.py::TestWebpService::test_convert_lossless_larger_than_lossy PASSED
tests/test_webp.py::TestWebpService::test_convert_rgba_preserves_alpha     PASSED
tests/test_webp.py::TestWebpService::test_convert_gif_animated_webp        PASSED
tests/test_webp.py::TestWebpService::test_convert_gif_first_frame_only     PASSED
```
