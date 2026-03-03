# Step 1 — Backend Schema: `ConvertWebpRequest`

## Goal

Define the Pydantic model that validates incoming WebP conversion requests.
This model is used by the router to deserialize multipart form fields and by
FastAPI to generate accurate OpenAPI documentation.

---

## File to modify

**`backend/app/models/schemas.py`** — append after `ResizeImageRequest`.

---

## Model definition

```python
class ConvertWebpRequest(BaseModel):
    """Request parameters for converting an image to WebP format."""

    quality: int = Field(
        80,
        ge=0,
        le=100,
        example=80,
        description=(
            "Lossy encoding quality 0–100. Higher = better quality, larger file. "
            "Ignored when lossless=True."
        ),
    )
    lossless: bool = Field(
        False,
        example=False,
        description=(
            "When True, use lossless WebP encoding. "
            "When False, use lossy encoding with the specified quality."
        ),
    )
    strip_metadata: bool = Field(
        True,
        example=True,
        description="Remove EXIF/XMP/ICC metadata from the output file.",
    )
    preserve_animation: bool = Field(
        True,
        example=True,
        description=(
            "When True and the input is an animated GIF, produce an animated WebP. "
            "When False, only the first frame is converted."
        ),
    )
```

---

## Field details

| Field               | Type | Default | Constraints | Notes                                                                       |
|---------------------|------|---------|-------------|-----------------------------------------------------------------------------|
| `quality`           | int  | `80`    | 0 ≤ x ≤ 100 | Maps directly to Pillow's `quality` parameter for WebP                      |
| `lossless`          | bool | `False` | —           | Pillow's `lossless=True` produces near-zero loss, larger file               |
| `strip_metadata`    | bool | `True`  | —           | Uses `ImageOps.exif_transpose` + raw pixel copy strategy                   |
| `preserve_animation`| bool | `True`  | —           | Triggers multi-frame save path when input is a GIF                         |

---

## Why a separate model (not reuse `CompressImageRequest`)

| `CompressImageRequest`                  | `ConvertWebpRequest`                              |
|-----------------------------------------|---------------------------------------------------|
| `quality` is a named preset (high/medium/low/tiny) | `quality` is a precise integer 0–100  |
| `max_dimension` controls resize          | No resize — dimensions are always preserved       |
| `output_format` is optional (keep source)| Output is **always** WebP — no format choice      |
| No lossless concept                      | First-class `lossless` boolean                    |
| No animation concept                     | `preserve_animation` for GIF → animated WebP      |

Keeping models separate follows the Single Responsibility Principle and keeps
OpenAPI docs crystal-clear with no optional fields that only make sense for one
code path.

---

## Validation rules enforced by Pydantic

- `quality` must be 0–100 (`ge=0, le=100`). Pillow will raise if out of range.
- `lossless`, `strip_metadata`, `preserve_animation` are booleans with safe defaults.
- No enum for quality — integers give users precise control (e.g., quality=85 for
  a sweet-spot between compression level common in professional tools).

---

## Router deserialization note

Because the endpoint uses `multipart/form-data`, values arrive as strings.
The router must cast them explicitly:

```python
quality: int = Form(80),
lossless: str = Form("false"),          # cast to bool: lossless.lower() == "true"
strip_metadata: str = Form("true"),     # same pattern
preserve_animation: str = Form("true"), # same pattern
```

This mirrors the pattern used in `routers/resize.py` for `maintain_aspect_ratio`.
