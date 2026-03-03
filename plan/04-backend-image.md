# Step 4 — Backend Image Compression Service

## Objective

Implement an image compression service using Pillow that supports JPEG, PNG, WebP, and GIF formats with configurable quality, resizing, and format conversion.

---

## Tasks

### 4.1 `app/services/image_service.py` — Image Compression Logic

```python
from PIL import Image, ImageOps
import uuid
from pathlib import Path
from app.config import settings

class ImageCompressor:
    """
    Compresses images using Pillow.

    Strategies:
    1. Quality reduction (JPEG/WebP quality parameter)
    2. Resolution downscale (max dimension constraint)
    3. Format conversion (e.g., PNG → WebP for massive savings)
    4. Metadata stripping (EXIF removal reduces size)
    5. PNG optimization (quantization, palette mode)
    """

    # Quality ranges:
    # JPEG: 1-95 (95 is max useful, 100 disables compression)
    # WebP: 1-100
    # PNG: uses optimize=True + compression level
    QUALITY_PRESETS = {
        "high":   {"jpeg_quality": 85, "webp_quality": 85, "png_compress": 6},
        "medium": {"jpeg_quality": 70, "webp_quality": 70, "png_compress": 7},
        "low":    {"jpeg_quality": 50, "webp_quality": 50, "png_compress": 8},
        "tiny":   {"jpeg_quality": 30, "webp_quality": 30, "png_compress": 9},
    }

    MAX_DIMENSION_MAP = {
        "original": None,
        "1920":  1920,
        "1280":  1280,
        "800":   800,
        "400":   400,
    }

    def __init__(self):
        self.output_dir = settings.output_dir

    async def compress(
        self,
        input_path: Path,
        quality: str = "medium",
        max_dimension: str = "original",
        output_format: str | None = None,
        strip_metadata: bool = True,
    ) -> dict:
        """
        Compress an image file.

        Args:
            input_path: Path to the source image
            quality: One of 'high', 'medium', 'low', 'tiny'
            max_dimension: Max width/height — 'original', '1920', '1280', '800', '400'
            output_format: Force output format (jpeg, png, webp) or None to keep original
            strip_metadata: Remove EXIF and other metadata

        Returns:
            dict with output_path, original_size, compressed_size, compression_ratio, dimensions
        """
        import asyncio
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self._compress_sync,
            input_path, quality, max_dimension, output_format, strip_metadata,
        )

    def _compress_sync(
        self,
        input_path: Path,
        quality: str,
        max_dimension: str,
        output_format: str | None,
        strip_metadata: bool,
    ) -> dict:
        original_size = input_path.stat().st_size

        # 1. Open image
        img = Image.open(input_path)
        original_dimensions = img.size  # (width, height)

        # 2. Handle transparency: if converting to JPEG, flatten alpha
        target_format = (output_format or self._detect_format(input_path)).lower()
        if target_format in ("jpeg", "jpg") and img.mode in ("RGBA", "LA", "PA"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background
        elif img.mode not in ("RGB", "RGBA", "L", "P"):
            img = img.convert("RGB")

        # 3. Strip metadata (re-create without EXIF)
        if strip_metadata:
            img = ImageOps.exif_transpose(img)  # Apply rotation before stripping
            data = list(img.getdata())
            clean_img = Image.new(img.mode, img.size)
            clean_img.putdata(data)
            img = clean_img

        # 4. Resize if requested
        max_dim = self.MAX_DIMENSION_MAP.get(max_dimension)
        if max_dim and (img.width > max_dim or img.height > max_dim):
            img.thumbnail((max_dim, max_dim), Image.LANCZOS)

        # 5. Determine save parameters
        preset = self.QUALITY_PRESETS.get(quality, self.QUALITY_PRESETS["medium"])
        ext_map = {"jpeg": ".jpg", "jpg": ".jpg", "png": ".png", "webp": ".webp", "gif": ".gif"}
        ext = ext_map.get(target_format, ".jpg")
        output_filename = f"{uuid.uuid4().hex}{ext}"
        output_path = self.output_dir / output_filename

        save_kwargs = {}
        if target_format in ("jpeg", "jpg"):
            save_kwargs = {
                "format": "JPEG",
                "quality": preset["jpeg_quality"],
                "optimize": True,
                "progressive": True,
            }
        elif target_format == "png":
            save_kwargs = {
                "format": "PNG",
                "optimize": True,
                "compress_level": preset["png_compress"],
            }
        elif target_format == "webp":
            save_kwargs = {
                "format": "WEBP",
                "quality": preset["webp_quality"],
                "method": 6,  # Slowest but best compression
            }
        elif target_format == "gif":
            save_kwargs = {
                "format": "GIF",
                "optimize": True,
            }

        # 6. Save
        img.save(output_path, **save_kwargs)

        # 7. Calculate results
        compressed_size = output_path.stat().st_size
        ratio = round((1 - compressed_size / original_size) * 100, 2) if original_size > 0 else 0

        return {
            "output_path": output_path,
            "output_filename": output_filename,
            "original_size": original_size,
            "compressed_size": compressed_size,
            "compression_ratio": ratio,
            "original_dimensions": original_dimensions,
            "output_dimensions": img.size,
            "output_format": target_format,
        }

    @staticmethod
    def _detect_format(path: Path) -> str:
        ext = path.suffix.lower()
        format_map = {
            ".jpg": "jpeg", ".jpeg": "jpeg",
            ".png": "png",
            ".webp": "webp",
            ".gif": "gif",
            ".bmp": "jpeg",  # Convert BMP to JPEG by default
            ".tiff": "jpeg", ".tif": "jpeg",
        }
        return format_map.get(ext, "jpeg")


image_compressor = ImageCompressor()
```

**Key decisions:**
- **Alpha channel handling**: When converting RGBA (e.g., PNG with transparency) to JPEG, composite onto white background to avoid black artifacts
- **EXIF transpose before strip**: Many phone photos have rotation stored in EXIF; apply it first, then strip
- **`Image.LANCZOS` for resize**: Highest quality downsampling filter
- **Progressive JPEG**: Loads gradually in browsers (better UX), typically slightly smaller file
- **WebP method=6**: Max compression effort; acceptable since this is local/batch processing
- **Thread pool execution**: Pillow operations are CPU-bound; `run_in_executor` keeps async loop free

### 4.2 Image-Specific Probe Utility

Add to `app/utils/media_utils.py`:

```python
def probe_image(file_path: Path) -> dict:
    """Extract image metadata using Pillow."""
    from PIL import Image

    img = Image.open(file_path)
    return {
        "width": img.width,
        "height": img.height,
        "format": img.format,
        "mode": img.mode,
        "file_size": file_path.stat().st_size,
        "has_alpha": img.mode in ("RGBA", "LA", "PA"),
    }
```

---

## Acceptance Criteria

- [ ] JPEG compression reduces file size at each quality level (high > medium > low > tiny)
- [ ] PNG → WebP conversion produces significantly smaller files
- [ ] RGBA PNG → JPEG does not produce black background (white fill applied)
- [ ] Resizing maintains aspect ratio and never upscales
- [ ] EXIF data is stripped from output (verify with `exiftool` or Pillow)
- [ ] GIF files are handled without crashing (even animated ones — saves first frame)
- [ ] Async execution doesn't block the event loop

---

## Files Created / Modified

| File                                    | Action   | Purpose                              |
| --------------------------------------- | -------- | ------------------------------------ |
| `backend/app/services/image_service.py` | CREATE   | Pillow-based image compression       |
| `backend/app/utils/media_utils.py`      | MODIFY   | Add `probe_image()` function         |
