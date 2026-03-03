import ffmpeg
import uuid
import os
from pathlib import Path
from app.config import settings
from app.utils.media_utils import probe_video

from typing import Optional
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
        custom_bitrate: Optional[str] = None,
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
import asyncio
import uuid
from pathlib import Path

import ffmpeg

from app.config import settings
from app.utils.media_utils import probe_video


class VideoCompressor:
    """
    Compresses video files using FFmpeg.

    Strategies:
    1. CRF mode (Constant Rate Factor) — quality-targeted compression
    2. Target bitrate mode — file-size-targeted compression
    3. Resolution downscale — reduce dimensions (e.g., 1080p → 720p)
    """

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
        custom_bitrate: Optional[str] = None,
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
            "movflags": "+faststart",
        }

        if custom_bitrate:
            output_opts["video_bitrate"] = custom_bitrate
        else:
            output_opts["crf"] = preset_config["crf"]

        # 6. Execute compression in a thread pool (CPU-bound)
        stream = stream.output(str(output_path), **output_opts)
        stream = stream.overwrite_output()

        loop = asyncio.get_event_loop()
        await loop.run_in_executor(None, lambda: stream.run(quiet=True))

        # 7. Calculate results
        original_size = input_path.stat().st_size
        compressed_size = output_path.stat().st_size
        ratio = (
            round((1 - compressed_size / original_size) * 100, 2)
            if original_size > 0
            else 0
        )

        return {
            "output_path": output_path,
            "output_filename": output_filename,
            "original_size": original_size,
            "compressed_size": compressed_size,
            "compression_ratio": ratio,
            "metadata": metadata,
        }


video_compressor = VideoCompressor()
