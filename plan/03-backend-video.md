# Step 3 — Backend Video Compression Service

## Objective

Implement a video compression service that wraps FFmpeg to transcode/compress uploaded videos with configurable quality, resolution, and codec settings.

---

## Tasks

### 3.1 `app/utils/media_utils.py` — Media Probe Helper

Before compressing, we need to inspect the source file (duration, resolution, bitrate, codec).

```python
import ffmpeg
import json
from pathlib import Path

def probe_video(file_path: Path) -> dict:
    """
    Uses ffprobe to extract video metadata.
    Returns dict with: duration, width, height, bitrate, codec, audio_codec, file_size.
    """
    try:
        probe = ffmpeg.probe(str(file_path))
        video_stream = next(
            (s for s in probe["streams"] if s["codec_type"] == "video"), None
        )
        audio_stream = next(
            (s for s in probe["streams"] if s["codec_type"] == "audio"), None
        )

        if not video_stream:
            raise ValueError("No video stream found")

        return {
            "duration": float(probe["format"].get("duration", 0)),
            "width": int(video_stream.get("width", 0)),
            "height": int(video_stream.get("height", 0)),
            "bitrate": int(probe["format"].get("bit_rate", 0)),
            "codec": video_stream.get("codec_name", "unknown"),
            "audio_codec": audio_stream.get("codec_name") if audio_stream else None,
            "file_size": int(probe["format"].get("size", 0)),
        }
    except ffmpeg.Error as e:
        raise RuntimeError(f"ffprobe failed: {e.stderr.decode() if e.stderr else str(e)}")
```

**Why:** Probing lets us:
- Show original metadata in the UI
- Calculate smart default bitrate targets
- Validate the file is actually a video

### 3.2 `app/services/video_service.py` — Core Compression Logic

```python
import ffmpeg
import uuid
import os
from pathlib import Path
from app.config import settings
from app.utils.media_utils import probe_video

class VideoCompressor:
    """
    Compresses video files using FFmpeg.

    Compression strategies:
    1. CRF mode (Constant Rate Factor) — best for quality-targeted compression
    2. Target bitrate mode — best for file-size-targeted compression
    3. Resolution downscale — reduce dimensions (e.g., 1080p → 720p)
    """

    # CRF ranges: 0 = lossless, 23 = default, 51 = worst
    # Reasonable range for "tiny" output: 28-35
    QUALITY_PRESETS = {
        "high": {"crf": 23, "preset": "slow"},
        "medium": {"crf": 28, "preset": "medium"},
        "low": {"crf": 33, "preset": "fast"},
        "tiny": {"crf": 38, "preset": "veryfast"},
    }

    RESOLUTION_MAP = {
        "original": None,
        "1080p": (1920, 1080),
        "720p": (1280, 720),
        "480p": (854, 480),
        "360p": (640, 360),
    }

    def __init__(self):
        self.output_dir = settings.output_dir

    async def compress(
        self,
        input_path: Path,
        quality: str = "medium",
        resolution: str = "original",
        output_format: str = "mp4",
        custom_bitrate: str | None = None,
    ) -> dict:
        """
        Compress a video file.

        Args:
            input_path: Path to the source video
            quality: One of 'high', 'medium', 'low', 'tiny'
            resolution: One of 'original', '1080p', '720p', '480p', '360p'
            output_format: Output container format (default: mp4)
            custom_bitrate: Optional bitrate override (e.g., '1M', '500k')

        Returns:
            dict with output_path, original_size, compressed_size, compression_ratio
        """
        # 1. Probe the input
        metadata = probe_video(input_path)

        # 2. Generate output filename
        output_filename = f"{uuid.uuid4().hex}.{output_format}"
        output_path = self.output_dir / output_filename

        # 3. Build FFmpeg pipeline
        stream = ffmpeg.input(str(input_path))

        # 4. Apply resolution scaling if requested
        target_res = self.RESOLUTION_MAP.get(resolution)
        if target_res:
            w, h = target_res
            # Scale to fit within target, maintain aspect ratio
            # -2 ensures dimensions are divisible by 2 (required by most codecs)
            stream = stream.filter(
                "scale",
                w=f"min({w},iw)",
                h=-2,
            )

        # 5. Build output options
        preset_config = self.QUALITY_PRESETS.get(quality, self.QUALITY_PRESETS["medium"])
        output_opts = {
            "vcodec": "libx264",
            "acodec": "aac",
            "audio_bitrate": "128k",
            "preset": preset_config["preset"],
            "movflags": "+faststart",  # Enable progressive download
        }

        if custom_bitrate:
            output_opts["video_bitrate"] = custom_bitrate
            # Two-pass would be better but adds complexity; CRF is fine for local use
        else:
            output_opts["crf"] = preset_config["crf"]

        # 6. Execute compression
        stream = stream.output(str(output_path), **output_opts)
        stream = stream.overwrite_output()

        # Run in a thread pool to avoid blocking the event loop
        import asyncio
        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: stream.run(quiet=True))

        # 7. Calculate results
        original_size = input_path.stat().st_size
        compressed_size = output_path.stat().st_size
        ratio = round((1 - compressed_size / original_size) * 100, 2) if original_size > 0 else 0

        return {
            "output_path": output_path,
            "output_filename": output_filename,
            "original_size": original_size,
            "compressed_size": compressed_size,
            "compression_ratio": ratio,
            "metadata": metadata,
        }


video_compressor = VideoCompressor()
```

**Key decisions:**
- **CRF mode by default**: Provides the best quality-to-size ratio without guessing bitrate
- **libx264 codec**: Universal compatibility; H.265 (libx265) could save ~30% more but has licensing and compatibility concerns
- **`movflags +faststart`**: Moves the moov atom to the beginning of the file for progressive playback
- **`run_in_executor`**: FFmpeg is CPU-bound and blocks; offloading to a thread pool keeps the event loop responsive
- **Scale filter with `min(target, iw)`**: Never upscales — only downscales if input is larger

### 3.3 `app/utils/file_utils.py` — File I/O Helpers

```python
import uuid
import aiofiles
from pathlib import Path
from fastapi import UploadFile
from app.config import settings

async def save_upload(upload: UploadFile, target_dir: Path) -> Path:
    """
    Stream an uploaded file to disk with a unique filename.
    Returns the saved file path.
    """
    ext = Path(upload.filename).suffix.lower() if upload.filename else ""
    filename = f"{uuid.uuid4().hex}{ext}"
    filepath = target_dir / filename

    async with aiofiles.open(filepath, "wb") as f:
        while chunk := await upload.read(1024 * 1024):  # 1MB chunks
            await f.write(chunk)

    return filepath


def cleanup_file(path: Path) -> None:
    """Remove a file if it exists. Silently ignore errors."""
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lower()


def is_allowed_video(filename: str) -> bool:
    return get_file_extension(filename) in settings.video_extensions


def is_allowed_image(filename: str) -> bool:
    return get_file_extension(filename) in settings.image_extensions
```

---

## Acceptance Criteria

- [ ] `probe_video()` returns correct metadata for a sample `.mp4` file
- [ ] `VideoCompressor.compress()` produces a valid output file smaller than input
- [ ] Different quality presets produce different file sizes (tiny < low < medium < high)
- [ ] Resolution downscale works correctly (e.g., 1080p input → 720p output)
- [ ] Large files don't block the event loop (async execution verified)
- [ ] `save_upload()` streams file to disk without loading entire file into memory

---

## Files Created / Modified

| File                                | Action | Purpose                                  |
| ----------------------------------- | ------ | ---------------------------------------- |
| `backend/app/utils/media_utils.py`  | CREATE | FFprobe wrapper for video metadata       |
| `backend/app/services/video_service.py` | CREATE | Video compression with FFmpeg        |
| `backend/app/utils/file_utils.py`   | CREATE | File save, cleanup, validation helpers   |
