import asyncio
import time
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps, ImageSequence

from app.config import settings


class WebpConverter:
    """
    Converts images to WebP format using Pillow.

    Supports:
    - Lossy and lossless encoding
    - Metadata stripping
    - Animated WebP from GIF inputs
    - Transparency (RGBA) preservation
    """

    SUPPORTED_FORMATS: frozenset = frozenset(
        {"jpg", "jpeg", "png", "gif", "bmp", "tiff", "tif", "webp"}
    )

    def __init__(self):
        self.output_dir = settings.output_dir

    # ── Public API ───────────────────────────────────────────────────────────

    async def convert(
        self,
        input_path: Path,
        quality: int = 80,
        lossless: bool = False,
        strip_metadata: bool = True,
        preserve_animation: bool = True,
        original_stem: Optional[str] = None,
    ) -> dict:
        """
        Convert an image file to WebP.

        Args:
            input_path:         Path to the source image on disk
            quality:            Lossy quality 0–100 (ignored when lossless=True)
            lossless:           Use lossless WebP encoding
            strip_metadata:     Remove EXIF/XMP metadata
            preserve_animation: Produce animated WebP if input is an animated GIF
            original_stem:      Original filename stem for naming the output file

        Returns:
            dict with keys:
                output_path       – absolute Path of the saved WebP file
                output_filename   – basename of the output file (for download URL)
                original_size     – int, source file size in bytes
                compressed_size   – int, output file size in bytes
                compression_ratio – float, compressed_size / original_size
                original_dimensions – tuple (width, height) of first frame
                is_animated       – bool, True when animated WebP was produced
        """
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(
            None,
            self._convert_sync,
            input_path,
            quality,
            lossless,
            strip_metadata,
            preserve_animation,
            original_stem,
        )

    # ── Private synchronous implementation ──────────────────────────────────

    def _convert_sync(
        self,
        input_path: Path,
        quality: int,
        lossless: bool,
        strip_metadata: bool,
        preserve_animation: bool,
        original_stem: Optional[str],
    ) -> dict:
        original_size = input_path.stat().st_size

        img = Image.open(input_path)
        original_dimensions = img.size  # (width, height) of first frame

        # Determine whether input is genuinely animated
        is_animated = (
            preserve_animation
            and hasattr(img, "n_frames")
            and img.n_frames > 1
        )

        # Build output path
        stem = original_stem or input_path.stem
        output_filename = f"{stem}_{int(time.time())}.webp"
        output_path = Path(self.output_dir) / output_filename

        if is_animated:
            self._save_animated(img, output_path, quality, lossless, strip_metadata)
        else:
            self._save_static(img, output_path, quality, lossless, strip_metadata)

        compressed_size = output_path.stat().st_size
        compression_ratio = round(compressed_size / original_size, 4) if original_size else 0.0

        return {
            "output_path": output_path,
            "output_filename": output_filename,
            "original_size": original_size,
            "compressed_size": compressed_size,
            "compression_ratio": compression_ratio,
            "original_dimensions": original_dimensions,
            "is_animated": is_animated,
        }

    def _save_static(
        self,
        img: Image.Image,
        output_path: Path,
        quality: int,
        lossless: bool,
        strip_metadata: bool,
    ) -> None:
        """Convert a single-frame image to WebP."""
        # Correct orientation from EXIF before any processing
        img = ImageOps.exif_transpose(img)

        # Preserve RGBA (WebP natively supports alpha channel)
        # Convert palette images with transparency to RGBA
        if img.mode == "P" and "transparency" in img.info:
            img = img.convert("RGBA")
        elif img.mode not in ("RGB", "RGBA", "L"):
            img = img.convert("RGB")

        if strip_metadata:
            img = self._strip_metadata(img)

        save_kwargs: dict = {
            "format": "WEBP",
            "lossless": lossless,
        }
        if not lossless:
            save_kwargs["quality"] = quality

        img.save(output_path, **save_kwargs)

    def _save_animated(
        self,
        img: Image.Image,
        output_path: Path,
        quality: int,
        lossless: bool,
        strip_metadata: bool,
    ) -> None:
        """Convert an animated GIF to animated WebP, preserving all frames."""
        frames: list[Image.Image] = []

        # Collect per-frame duration (milliseconds)
        durations: list[int] = []

        for frame in ImageSequence.Iterator(img):
            frame_copy = frame.copy().convert("RGBA")
            if strip_metadata:
                frame_copy = self._strip_metadata(frame_copy)
            frames.append(frame_copy)
            durations.append(frame.info.get("duration", 100))  # default 100ms

        if not frames:
            raise ValueError("GIF contained no frames")

        save_kwargs: dict = {
            "format": "WEBP",
            "save_all": True,
            "append_images": frames[1:],
            "loop": img.info.get("loop", 0),
            "duration": durations,
            "lossless": lossless,
        }
        if not lossless:
            save_kwargs["quality"] = quality

        frames[0].save(output_path, **save_kwargs)

    @staticmethod
    def _strip_metadata(img: Image.Image) -> Image.Image:
        """
        Return a new Image with no EXIF/XMP/ICC metadata by copying raw pixel data.

        Strategy: create a fresh Image of the same mode/size and populate it
        with getdata() / putdata(). This is the same approach used in
        image_service.py and guarantees no metadata survives.
        """
        clean = Image.new(img.mode, img.size)
        clean.putdata(list(img.getdata()))
        return clean


# Module-level singleton — injected into the router
webp_converter = WebpConverter()
