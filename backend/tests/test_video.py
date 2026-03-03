from pathlib import Path

import pytest

from app.services.video_service import video_compressor
from app.utils.media_utils import probe_video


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
            resolution="360p",
        )
        metadata = probe_video(result["output_path"])
        assert metadata["height"] <= 360
        Path(result["output_path"]).unlink(missing_ok=True)
