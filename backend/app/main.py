from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse

from app.config import settings
from app.routers import health, compress, resize, convert

TAGS_METADATA = [
    {
        "name": "health",
        "description": "Service liveness and dependency checks (FFmpeg availability).",
    },
    {
        "name": "compress",
        "description": (
            "Submit video/image compression jobs, poll their status, "
            "download results, and manage the job queue."
        ),
    },
    {
        "name": "resize",
        "description": "Resize images to exact or aspect-ratio-preserving dimensions.",
    },
    {
        "name": "convert",
        "description": (
            "Convert images to WebP format with lossy/lossless encoding, "
            "metadata stripping, and animated WebP support for GIF inputs."
        ),
    },
]


def create_app() -> FastAPI:
    """Application factory — creates and configures the FastAPI app."""

    app = FastAPI(
        title="TinyMedia API",
        description=(
            "## Local media compression service\n\n"
            "Upload a **video** or **image**, choose quality/resolution presets, "
            "and download the compressed result.\n\n"
            "### Quick start\n"
            "1. `POST /api/compress/video` or `POST /api/compress/image` — submit a job\n"
            "2. `GET /api/status/{job_id}` — poll until `status == completed`\n"
            "3. `GET /api/download/{filename}` — fetch the output file\n"
        ),
        version="1.0.0",
        openapi_tags=TAGS_METADATA,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
        contact={
            "name": "TinyMedia",
        },
        license_info={
            "name": "MIT",
        },
    )

    # CORS — allow Vite dev server
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:51111",
            "http://127.0.0.1:51111",
            "http://localhost:51111",
            "http://127.0.0.1:51111",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Ensure media directories exist on startup
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.output_dir.mkdir(parents=True, exist_ok=True)

    # Register routers
    app.include_router(health.router,   prefix="/api")
    app.include_router(compress.router, prefix="/api/compress")
    app.include_router(resize.router,   prefix="/api/resize")
    app.include_router(convert.router,  prefix="/api/convert")

    @app.get("/", include_in_schema=False)
    async def root_redirect():
        """Redirect bare root to Swagger UI."""
        return RedirectResponse(url="/api/docs")

    return app


app = create_app()
