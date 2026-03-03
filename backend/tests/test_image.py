from pathlib import Path

import pytest
from PIL import Image

from app.services.image_service import image_compressor


class TestImageCompressor:
    @pytest.mark.asyncio
    async def test_compress_jpeg_reduces_size(self, tmp_path):
        """JPEG compression should produce a smaller file."""
        img = Image.new("RGB", (1000, 1000), color="red")
        large_img = tmp_path / "large.jpg"
        img.save(large_img, "JPEG", quality=100)

        result = await image_compressor.compress(
            input_path=large_img,
            quality="low",
        )
        assert result["compressed_size"] < result["original_size"]
        assert result["compression_ratio"] > 0
        Path(result["output_path"]).unlink(missing_ok=True)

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
        """PNG → WebP conversion should work and produce correct format."""
        result = await image_compressor.compress(
            input_path=sample_image,
            output_format="webp",
        )
        assert result["output_format"] == "webp"
        assert Path(result["output_path"]).suffix == ".webp"
        Path(result["output_path"]).unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_rgba_to_jpeg_no_black_background(self, tmp_path):
        """RGBA → JPEG should fill transparent areas with white, not black."""
        img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
        source = tmp_path / "transparent.png"
        img.save(source)

        result = await image_compressor.compress(
            input_path=source,
            output_format="jpeg",
        )
        output_img = Image.open(result["output_path"])
        pixel = output_img.getpixel((0, 0))
        assert pixel == (255, 255, 255)
        Path(result["output_path"]).unlink(missing_ok=True)
