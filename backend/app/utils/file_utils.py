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
import uuid
from pathlib import Path

import aiofiles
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
    """Get the lowercase file extension including the dot."""
    return Path(filename).suffix.lower()


def is_allowed_video(filename: str) -> bool:
    """Check if the file extension is an allowed video format."""
    return get_file_extension(filename) in settings.video_extensions


def is_allowed_image(filename: str) -> bool:
    """Check if the file extension is an allowed image format."""
    return get_file_extension(filename) in settings.image_extensions
