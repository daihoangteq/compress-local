# Convert to WebP Feature — Overview

## Feature Summary

Add a dedicated **Convert to WebP** capability to TinyMedia. Users upload any supported
image (JPEG, PNG, GIF, BMP, TIFF, WebP) and convert it to **WebP format** with fine-grained
control over encoding mode (lossy vs. lossless), quality, metadata stripping, and
animated WebP support for GIF inputs. The converted image is returned for download via
the same job-based async workflow already used for compression and resize.

---

## Why a Dedicated Feature (not reuse Compress)

The existing `POST /api/compress/image` endpoint already accepts `output_format=webp`
but it is opinionated for **size reduction** (quality presets, max-dimension caps).

Convert-to-WebP is different:
- The primary goal is **format conversion**, not size reduction.
- It exposes **lossless mode** (quality = 100 + lossless flag) which has no equivalent
  in the compress presets.
- It supports **animated WebP** output from GIF inputs.
- Quality is expressed as a **0–100 integer** (not a named preset like "medium").
- Users may want to convert while keeping original dimensions exactly — no accidental
  downscale.

Keeping this as a separate route provides a cleaner API surface and avoids polluting
the compress endpoint with conditionally-relevant parameters.

---

## User Stories

| # | As a user I want to…                                                     | Acceptance criteria                                                                 |
|---|--------------------------------------------------------------------------|-------------------------------------------------------------------------------------|
| 1 | Upload a JPEG / PNG / GIF / BMP / TIFF and get a WebP back               | Output MIME type is `image/webp`; file extension is `.webp`                         |
| 2 | Choose lossy conversion with a quality slider (0–100)                    | Output file quality matches the value; lower value = smaller file                  |
| 3 | Choose lossless conversion                                               | Output is a lossless WebP; quality slider is disabled in lossless mode             |
| 4 | Strip EXIF / XMP metadata from the output                                | Toggle switch; when enabled the output contains no EXIF data                       |
| 5 | Preserve animation when converting a GIF                                 | Output is an animated WebP containing all frames                                   |
| 6 | See the original file size vs. converted file size                       | Result card shows both sizes and a compression ratio                               |
| 7 | Download the converted WebP immediately after processing completes       | Auto-download triggers, same as compress/resize features                           |

---

## Architecture

```
Frontend (React)                           Backend (FastAPI)
┌──────────────────────────┐               ┌────────────────────────────────┐
│  WebpOptions.tsx          │  POST         │  /api/convert/webp             │
│  ┌────────────────────┐   │ multipart/    │  ┌──────────────────────────┐  │
│  │ Quality slider 0-100│──────────────────▶│  routers/convert.py        │  │
│  │ Lossless toggle     │   │  form         │  └───────────┬──────────────┘  │
│  │ Strip metadata      │   │               │              │                 │
│  │ Animated WebP info  │   │  GET          │  ┌───────────▼──────────────┐  │
│  └────────────────────┘   │ /api/status/  │  │ services/                │  │
│                           ◀──────────────────│   webp_service.py         │  │
│  useWebpConvert.ts        │  :id           │  │   (Pillow Image.save     │  │
└──────────────────────────┘               │  │    format='WEBP')         │  │
                                           │  └──────────────────────────┘  │
                                           └────────────────────────────────┘
```

### Reused infrastructure (no changes needed)

| Component                                           | Reused as-is |
|-----------------------------------------------------|--------------|
| `JobStore` / `Job` dataclass (`tasks/processor.py`) | ✅            |
| `save_upload` / `cleanup_file` (`utils/file_utils`) | ✅            |
| `JobResponse` / `JobListResponse` (schemas)         | ✅            |
| `/api/status/{job_id}` poll endpoint                | ✅            |
| `/api/download/{filename}` endpoint                 | ✅            |
| `/api/jobs` list endpoint                           | ✅            |
| `ProgressBar`, `ResultCard`, `FileList` components  | ✅            |
| `useUpload` hook                                    | ✅            |

---

## API Contract

### `POST /api/convert/webp`

**Content-Type:** `multipart/form-data`

| Field            | Type      | Required | Default | Description                                               |
|------------------|-----------|----------|---------|-----------------------------------------------------------|
| `file`           | UploadFile| yes      | —       | Source image (jpg, png, gif, bmp, tiff, webp)             |
| `quality`        | int       | no       | `80`    | Lossy quality 0–100 (ignored when `lossless=true`)        |
| `lossless`       | str       | no       | `"false"`| `"true"` to use lossless encoding                        |
| `strip_metadata` | str       | no       | `"true"` | `"true"` to strip EXIF/XMP metadata                     |
| `preserve_animation` | str   | no       | `"true"` | `"true"` to output animated WebP from GIF inputs        |

**Response:** `JobResponse` (same schema used by compress and resize)

**Error codes:**

| Code | Condition                                      |
|------|------------------------------------------------|
| 400  | Unsupported file format (e.g., `.pdf`, `.txt`) |
| 400  | `quality` out of range (< 0 or > 100)          |
| 413  | File exceeds `MAX_FILE_SIZE_MB`                |

---

## Pillow WebP encoding notes

```python
# Lossy
img.save(output_path, format="WEBP", quality=80, lossless=False)

# Lossless
img.save(output_path, format="WEBP", quality=100, lossless=True)

# Animated (GIF frames)
frames[0].save(
    output_path,
    format="WEBP",
    save_all=True,
    append_images=frames[1:],
    loop=0,
    duration=frame_duration_ms,
)
```

> Pillow's WebP support requires the `libwebp` system library. It ships with the
> `pillow` PyPI package on all major platforms; no extra install required.

---

## Implementation Steps

| Step | Document                         | Summary                                                            |
|------|----------------------------------|--------------------------------------------------------------------|
| 1    | `01-backend-schema.md`           | New Pydantic request model `ConvertWebpRequest`                    |
| 2    | `02-backend-service.md`          | `webp_service.py` — Pillow-based WebP conversion with anim support |
| 3    | `03-backend-router.md`           | `/api/convert/webp` endpoint + background task wiring              |
| 4    | `04-backend-register.md`         | Register convert router in `main.py`, update tags metadata         |
| 5    | `05-frontend-types.md`           | TypeScript types for WebP conversion options                       |
| 6    | `06-frontend-api.md`             | `convertToWebp()` function in `api.ts`                             |
| 7    | `07-frontend-components.md`      | `WebpOptions.tsx` — quality slider, lossless toggle, metadata strip |
| 8    | `08-frontend-hook.md`            | `useWebpConvert.ts` hook for state management & submission          |
| 9    | `09-frontend-integration.md`     | Wire WebpOptions + useWebpConvert into `App.tsx`                    |
| 10   | `10-testing.md`                  | Backend unit tests + manual frontend QA checklist                  |

---

## Files Created / Modified

### New files

| File                                           | Purpose                                           |
|------------------------------------------------|---------------------------------------------------|
| `backend/app/services/webp_service.py`         | Core WebP conversion logic (Pillow)               |
| `backend/app/routers/convert.py`               | FastAPI router for `/api/convert/*`               |
| `frontend/src/components/WebpOptions.tsx`      | UI for quality, lossless, metadata, animation     |
| `frontend/src/hooks/useWebpConvert.ts`         | React hook for WebP conversion state & submission |
| `backend/tests/test_webp.py`                   | Pytest tests for WebP service & API endpoint      |

### Modified files

| File                                    | Change                                                        |
|-----------------------------------------|---------------------------------------------------------------|
| `backend/app/models/schemas.py`         | Add `ConvertWebpRequest` model                                |
| `backend/app/main.py`                   | Import & register `convert` router; add to `TAGS_METADATA`   |
| `frontend/src/types/index.ts`           | Add `ConvertWebpOptions` interface                            |
| `frontend/src/services/api.ts`          | Add `convertToWebp()` function                                |
| `frontend/src/App.tsx`                  | Add webp mode tab, wire `WebpOptions` + `useWebpConvert`      |
