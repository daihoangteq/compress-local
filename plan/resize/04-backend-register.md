# Step 4 — Register Resize Router in `main.py`

## Goal

Wire the new `resize` router into the FastAPI application so that
`/api/resize/image` becomes available, and update the OpenAPI tag metadata
so Swagger UI groups resize endpoints under their own section.

---

## File to modify

**`backend/app/main.py`**

---

## Changes

### 1. Import the resize router

Add to the import block:

```python
from app.routers import health, compress, resize   # ← add resize
```

### 2. Add OpenAPI tag metadata

Append to `TAGS_METADATA`:

```python
{
    "name": "resize",
    "description": "Resize images to exact or aspect-ratio-preserving dimensions.",
},
```

### 3. Register the router

After the existing `app.include_router(compress.router, …)` line:

```python
app.include_router(resize.router, prefix="/api")
```

---

## Updated `main.py` diff (conceptual)

```diff
 from app.routers import health, compress
+from app.routers import resize

 TAGS_METADATA = [
     { "name": "health", … },
     { "name": "compress", … },
+    {
+        "name": "resize",
+        "description": "Resize images to exact or aspect-ratio-preserving dimensions.",
+    },
 ]

     app.include_router(health.router, prefix="/api")
     app.include_router(compress.router, prefix="/api")
+    app.include_router(resize.router, prefix="/api")
```

---

## Verification

After this step you should be able to:

1. `uvicorn app.main:app --reload`
2. Open `http://localhost:8000/api/docs`
3. See a **resize** section with the `POST /api/resize/image` endpoint listed
4. The endpoint schema shows all form fields (file, width, height, maintain_aspect_ratio, resample, output_format)

---

## Risk: router prefix collisions

The `/api/resize/image` path does not collide with any existing route:

| Existing              | New                  |
|-----------------------|----------------------|
| `/api/compress/video` | `/api/resize/image`  |
| `/api/compress/image` |                      |
| `/api/status/{id}`    |                      |
| `/api/download/{fn}`  |                      |
| `/api/jobs`           |                      |
| `/api/health`         |                      |

No conflicts.
