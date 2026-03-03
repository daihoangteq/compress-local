# Step 2 — Backend Service: `resize_service.py`

## Goal

Create `backend/app/services/resize_service.py` — a standalone service that uses
**Pillow** to resize an image to exact or aspect-ratio-preserving dimensions.

---

## File to create

**`backend/app/services/resize_service.py`**

---

## Class design

```
ImageResizer
├── RESAMPLE_FILTERS: dict          # maps string → PIL filter constant
├── __init__(output_dir)            # injected from settings
├── async resize(…) → dict          # public async API
└── _resize_sync(…) → dict          # blocking Pillow work (runs in executor)
```

---

## Full implementation

```python
import asyncio
import uuid
from pathlib import Path
from typing import Optional

from PIL import Image

from app.config import settings


class ImageResizer:
    """
    Resizes images to exact or aspect-ratio-preserving dimensions using Pillow.

    Strategies:
    1. Exact resize  — stretches/squishes to width×height (maintain_aspect_ratio=False)
    2. Contain resize — fits inside width×height keeping ratio (maintain_aspect_ratio=True)
    """

    RESAMPLE_FILTERS = {
        "lanczos": Image.LANCZOS,
        "bilinear": Image.BILINEAR,
        "nearest": Image.NEAREST,
    }

    def __init__(self):
        self.output_dir = settings.output_dir

    async def resize(
        self,
        input_path: Path,
        width: int,
        height: int,
        maintain_aspect_ratio: bool = False,
        resample: str = "lanczos",
        output_format: Optional[str] = None,
    ) -> dict:
        """
        Resize an image file.

        Args:
            input_path:             Path to source image on disk
            width:                  Target width in pixels
            height:                 Target height in pixels
            maintain_aspect_ratio:  If True, use thumbnail (contain) strategy
            resample:               One of 'lanczos', 'bilinear', 'nearest'
            output_format:          Force output format or None to keep original

        Returns:
            dict with output_path, output_filename, sizes, dimensions, etc.
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self._resize_sync,
            input_path,
            width,
            height,
            maintain_aspect_ratio,
            resample,
            output_format,
        )

    def _resize_sync(
        self,
        input_path: Path,
        width: int,
        height: int,
        maintain_aspect_ratio: bool,
        resample: str,
        output_format: Optional[str],
    ) -> dict:
        original_size = input_path.stat().st_size

        # 1. Open & record original dimensions
        img = Image.open(input_path)
        original_dimensions = img.size  # (w, h)

        # 2. Determine resampling filter
        pil_filter = self.RESAMPLE_FILTERS.get(resample, Image.LANCZOS)

        # 3. Resize
        if maintain_aspect_ratio:
            # thumbnail() mutates in-place, fits INSIDE the box, preserves ratio
            img.thumbnail((width, height), pil_filter)
        else:
            img = img.resize((width, height), pil_filter)

        # 4. Determine output format
        target_format = (output_format or self._detect_format(input_path)).lower()

        # 5. Handle transparency → JPEG
        if target_format in ("jpeg", "jpg") and img.mode in ("RGBA", "LA", "PA"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            img = background
        elif img.mode not in ("RGB", "RGBA", "L", "P"):
            img = img.convert("RGB")

        # 6. Build output path
        ext_map = {"jpeg": ".jpg", "jpg": ".jpg", "png": ".png", "webp": ".webp", "gif": ".gif"}
        ext = ext_map.get(target_format, ".jpg")
        output_filename = f"{uuid.uuid4().hex}{ext}"
        output_path = self.output_dir / output_filename

        # 7. Save with sensible defaults per format
        save_kwargs: dict = {}
        if target_format in ("jpeg", "jpg"):
            save_kwargs = {"format": "JPEG", "quality": 95, "optimize": True}
        elif target_format == "png":
            save_kwargs = {"format": "PNG", "optimize": True}
        elif target_format == "webp":
            save_kwargs = {"format": "WEBP", "quality": 95, "method": 6}
        elif target_format == "gif":
            save_kwargs = {"format": "GIF"}

        img.save(output_path, **save_kwargs)

        # 8. Collect results
        output_size = output_path.stat().st_size

        return {
            "output_path": output_path,
            "output_filename": output_filename,
            "original_size": original_size,
            "compressed_size": output_size,          # re-use field name for job compat
            "compression_ratio": (
                round((1 - output_size / original_size) * 100, 2)
                if original_size > 0 else 0
            ),
            "original_dimensions": original_dimensions,
            "output_dimensions": img.size,
            "output_format": target_format,
        }

    @staticmethod
    def _detect_format(path: Path) -> str:
        ext = path.suffix.lower()
        format_map = {
            ".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png",
            ".webp": "webp", ".gif": "gif", ".bmp": "jpeg",
            ".tiff": "jpeg", ".tif": "jpeg",
        }
        return format_map.get(ext, "jpeg")


# Singleton — import this in the router
image_resizer = ImageResizer()
```

---

## Key design choices

| Decision | Rationale |
|----------|-----------|
| `thumbnail()` for aspect-ratio mode | PIL's `thumbnail()` is a well-tested "contain" resize — it never exceeds the box and never distorts. |
| `resize()` for exact mode | `Image.resize()` stretches to exact target, giving users full control. |
| High default quality (95) | Resize is not a compression operation — we want to preserve fidelity. Users who also want to compress can use the existing compress endpoint on the resized output. |
| Runs in thread executor | Pillow is CPU-bound; `run_in_executor` keeps the event loop responsive. |
| Singleton pattern | Matches `image_compressor` and `video_compressor` patterns already in the codebase. |

---

## Edge cases handled

1. **RGBA → JPEG**: flattens alpha channel to white background.
2. **Unusual colour modes** (CMYK, LAB): converts to RGB before save.
3. **Same dimensions requested**: Pillow handles this gracefully (no-op resize).
4. **Very small dimensions** (1×1): allowed — Pydantic validates `gt=0`.
