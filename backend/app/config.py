from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    """Application configuration loaded from environment variables / .env file."""

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True

    # Storage
    upload_dir: Path = Path("./media/uploads")
    output_dir: Path = Path("./media/outputs")

    # Limits
    max_file_size_mb: int = 500
    allowed_video_extensions: str = ".mp4,.mov,.avi,.mkv,.webm,.flv"
    allowed_image_extensions: str = ".jpg,.jpeg,.png,.webp,.gif,.bmp,.tiff"

    @property
    def max_file_size_bytes(self) -> int:
        return self.max_file_size_mb * 1024 * 1024

    @property
    def video_extensions(self) -> list[str]:
        return [e.strip() for e in self.allowed_video_extensions.split(",")]

    @property
    def image_extensions(self) -> list[str]:
        return [e.strip() for e in self.allowed_image_extensions.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
