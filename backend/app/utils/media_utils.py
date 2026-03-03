
# NOTE: This module requires ffmpeg to be installed on your system.
# ffmpeg is NOT installed via project scripts. Please install ffmpeg manually:
#   - macOS: brew install ffmpeg
#   - Ubuntu/Debian: sudo apt-get install ffmpeg
#   - Windows: Download from https://ffmpeg.org/download.html

from pathlib import Path
import ffmpeg
from PIL import Image as PILImage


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
        raise RuntimeError(
            f"ffprobe failed: {e.stderr.decode() if e.stderr else str(e)}"
        )


def probe_image(file_path: Path) -> dict:
    """Extract image metadata using Pillow."""
    img = PILImage.open(file_path)
    return {
        "width": img.width,
        "height": img.height,
        "format": img.format,
        "mode": img.mode,
        "file_size": file_path.stat().st_size,
        "has_alpha": img.mode in ("RGBA", "LA", "PA"),
    }
