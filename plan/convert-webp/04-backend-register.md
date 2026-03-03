# Step 4 — Backend Register: Update `main.py`

## Goal

Register the new `convert` router in `main.py` so that the
`POST /api/convert/webp` endpoint is served by the FastAPI application.
Also add a `"convert"` entry to `TAGS_METADATA` so the endpoint appears
in its own named section in the Swagger UI (`/api/docs`).

---

## File to modify

**`backend/app/main.py`**

---

## Current state (relevant section)

```python
from app.routers import health, compress, resize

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
]
```

And inside `create_app()`:

```python
app.include_router(health.router, prefix="/api")
app.include_router(compress.router, prefix="/api/compress")
app.include_router(resize.router, prefix="/api/resize")
```

---

## Changes required

### 1. Import the new router

```python
# Before
from app.routers import health, compress, resize

# After
from app.routers import health, compress, resize, convert
```

### 2. Add tag metadata entry

Add a new entry to `TAGS_METADATA` **after** the `"resize"` entry:

```python
{
    "name": "convert",
    "description": (
        "Convert images to WebP format with lossy/lossless encoding, "
        "metadata stripping, and animated WebP support for GIF inputs."
    ),
},
```

### 3. Register the router with a prefix

Inside `create_app()`, after the resize router registration:

```python
app.include_router(convert.router, prefix="/api/convert")
```

---

## Final state of the relevant sections

```python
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
```

Inside `create_app()`:

```python
app.include_router(health.router,   prefix="/api")
app.include_router(compress.router, prefix="/api/compress")
app.include_router(resize.router,   prefix="/api/resize")
app.include_router(convert.router,  prefix="/api/convert")
```

---

## Verification

After the change, reload the dev server and confirm:

1. `GET /api/docs` shows a **Convert** section with `POST /api/convert/webp`.
2. `GET /api/openapi.json` contains `"/api/convert/webp"` in the `paths` object.
3. `POST /api/convert/webp` with a small JPEG returns a valid `JobResponse`.

---

## Why `prefix="/api/convert"`

Consistent with the existing URL structure:

| Router  | Prefix          | Endpoints                    |
|---------|-----------------|------------------------------|
| compress| `/api/compress` | `/api/compress/video`, `/api/compress/image` |
| resize  | `/api/resize`   | `/api/resize/image`          |
| convert | `/api/convert`  | `/api/convert/webp`          |

Future convert endpoints (e.g., `/api/convert/avif`) can be added to the same
router without any change to `main.py`.
