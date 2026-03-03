# Step 1 — Backend Schema: `ResizeImageRequest`

## Goal

Define the Pydantic model that validates incoming resize requests. This model is used
by the router to deserialize form fields and by the OpenAPI docs to document the API.

---

## File to modify

**`backend/app/models/schemas.py`** — append after `CompressImageRequest`.

---

## Model definition

```python
class ResizeImageRequest(BaseModel):
    """Request parameters for image resize."""

    width: int = Field(
        ...,
        gt=0,
        le=10000,
        example=800,
        description="Target width in pixels (1–10 000)",
    )
    height: int = Field(
        ...,
        gt=0,
        le=10000,
        example=600,
        description="Target height in pixels (1–10 000)",
    )
    maintain_aspect_ratio: bool = Field(
        False,
        example=False,
        description=(
            "When True the server will fit the image inside the width×height box "
            "while preserving the original aspect ratio (uses 'contain' strategy). "
            "When False the image is resized to exactly width×height."
        ),
    )
    resample: str = Field(
        "lanczos",
        example="lanczos",
        description="Resampling filter: lanczos | bilinear | nearest",
    )
    output_format: Optional[str] = Field(
        None,
        example="webp",
        description="Output format override (jpg, png, webp). Defaults to source format.",
    )
```

---

## Field details

| Field                  | Type   | Default     | Constraints     | Notes                                                                  |
|------------------------|--------|-------------|-----------------|------------------------------------------------------------------------|
| `width`                | int    | *required*  | 1 ≤ x ≤ 10 000 | Target width in px                                                     |
| `height`               | int    | *required*  | 1 ≤ x ≤ 10 000 | Target height in px                                                    |
| `maintain_aspect_ratio`| bool   | `False`     | —               | Server-side "contain" resize if True                                   |
| `resample`             | str    | `"lanczos"` | enum-like       | Maps to `Image.LANCZOS`, `Image.BILINEAR`, `Image.NEAREST`            |
| `output_format`        | str?   | `None`      | jpg/png/webp    | `None` → keep source format                                           |

---

## Why a separate model (not reuse `CompressImageRequest`)

- Resize requires explicit `width` + `height` (mandatory) — compress uses `max_dimension`.
- Resize has no `quality` or `strip_metadata` field — those are compression concerns.
- Keeping models separate follows the Single Responsibility Principle and makes
  OpenAPI docs crystal-clear.

---

## Validation rules enforced by Pydantic

- `width` and `height` must be positive integers (`gt=0`).
- Upper bound of 10 000 px prevents accidental memory bombs.
- `resample` is validated at the service layer (not an enum in the schema — keeps the
  schema simple; the service returns a 400-equivalent error for unknown values).
