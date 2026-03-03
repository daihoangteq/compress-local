import pytest


class TestHealthEndpoint:
    @pytest.mark.asyncio
    async def test_health_returns_ok(self, client):
        response = await client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "ffmpeg" in data


class TestCompressEndpoints:
    @pytest.mark.asyncio
    async def test_upload_invalid_extension_returns_400(self, client, tmp_path):
        fake = tmp_path / "test.exe"
        fake.write_text("not media")
        with open(fake, "rb") as f:
            response = await client.post(
                "/api/compress/video",
                files={"file": ("test.exe", f, "application/octet-stream")},
                data={
                    "quality": "medium",
                    "resolution": "original",
                    "output_format": "mp4",
                },
            )
        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_compress_image_returns_job(self, client, sample_image):
        with open(sample_image, "rb") as f:
            response = await client.post(
                "/api/compress/image",
                files={"file": ("test.png", f, "image/png")},
                data={
                    "quality": "medium",
                    "max_dimension": "original",
                    "strip_metadata": "true",
                },
            )
        assert response.status_code == 200
        data = response.json()
        assert "job_id" in data
        assert data["status"] in ("pending", "processing", "completed")


class TestStatusEndpoint:
    @pytest.mark.asyncio
    async def test_nonexistent_job_returns_404(self, client):
        response = await client.get("/api/status/nonexistent-id")
        assert response.status_code == 404
