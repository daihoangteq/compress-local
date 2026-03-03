# Image Resize Feature — Overview

## Feature Summary

Add a dedicated **image resize** capability to TinyMedia. Users upload an image, specify
exact target dimensions (e.g. 300×300 → 70×80), and optionally lock/unlock the aspect
ratio. The resized image is returned for download, following the same job-based async
workflow the app already uses for compression.

---

## User Stories

| # | As a user I want to …                                                | Acceptance criteria                                                       |
|---|----------------------------------------------------------------------|---------------------------------------------------------------------------|
| 1 | Upload an image and set exact Width × Height                         | Both inputs accept positive integers; server produces an image at that size |
| 2 | Lock aspect ratio so changing one dimension auto-calculates the other | Toggle button; when locked, changing width recomputes height and vice-versa |
| 3 | Unlock aspect ratio to set arbitrary dimensions                      | Both inputs become independently editable                                 |
| 4 | Choose an output format (keep original / JPEG / PNG / WebP)          | Output file matches the selected format                                   |
| 5 | Choose a resampling algorithm (Lanczos, Bilinear, Nearest)           | Server uses the selected Pillow filter                                    |
| 6 | See the original image dimensions after upload                       | Displayed in the UI as "Current size: W × H"                              |
| 7 | Download the resized image when processing completes                 | Auto-download triggers, same as compress feature                          |

---

## Architecture

```
Frontend (React)                          Backend (FastAPI)
┌─────────────────────┐                  ┌──────────────────────────────┐
│  ResizeOptions.tsx   │  POST            │  /api/resize/image           │
│  ┌───────────────┐   │ multipart/form   │  ┌────────────────────────┐  │
│  │ Width × Height │──────────────────────▶│  routers/resize.py       │  │
│  │ Lock AR toggle │   │                  │  └──────────┬─────────────┘  │
│  │ Format select  │   │                  │             │                │
│  │ Resample algo  │   │  GET             │  ┌──────────▼─────────────┐  │
│  └───────────────┘   │ /api/status/:id   │  │ services/              │  │
│                      ◀──────────────────────│   resize_service.py     │  │
│  useResize.ts        │                  │  │   (Pillow Image.resize) │  │
└─────────────────────┘                  │  └──────────────────────────┘  │
                                         └──────────────────────────────┘
```

The resize feature **re-uses** the existing:
- `JobStore` / `Job` dataclass (task processor)
- `save_upload` / `cleanup_file` (file utilities)
- `JobResponse` / `JobListResponse` (schemas)
- `/api/status/{job_id}`, `/api/download/{filename}`, `/api/jobs` (existing endpoints)

---

## Implementation Steps

| Step | Document                        | Summary                                                       |
|------|---------------------------------|---------------------------------------------------------------|
| 1    | `01-backend-schema.md`          | New Pydantic request model `ResizeImageRequest`               |
| 2    | `02-backend-service.md`         | `resize_service.py` — Pillow-based resize with aspect ratio   |
| 3    | `03-backend-router.md`          | `/api/resize/image` endpoint + background task wiring         |
| 4    | `04-backend-register.md`        | Register resize router in `main.py`, update tags metadata     |
| 5    | `05-frontend-types.md`          | TypeScript types for resize options                           |
| 6    | `06-frontend-api.md`            | `resizeImage()` function in `api.ts`                          |
| 7    | `07-frontend-components.md`     | `ResizeOptions.tsx` — dimension inputs + aspect ratio lock     |
| 8    | `08-frontend-hook.md`           | `useResize.ts` hook for state management                      |
| 9    | `09-frontend-integration.md`    | Wire ResizeOptions + useResize into `App.tsx`                 |
| 10   | `10-testing.md`                 | Backend unit tests + manual frontend QA checklist             |

---

## Files Created / Modified

### New files
| File                                        | Purpose                                  |
|---------------------------------------------|------------------------------------------|
| `backend/app/services/resize_service.py`    | Core resize logic (Pillow)               |
| `backend/app/routers/resize.py`             | FastAPI router for `/api/resize/*`       |
| `frontend/src/components/ResizeOptions.tsx`  | UI for width/height/aspect-ratio/format  |
| `frontend/src/hooks/useResize.ts`           | React hook for resize state & submission |
| `backend/tests/test_resize.py`              | Pytest tests for resize service & API    |

### Modified files
| File                                        | Change                                         |
|---------------------------------------------|-------------------------------------------------|
| `backend/app/models/schemas.py`             | Add `ResizeImageRequest` model                  |
| `backend/app/main.py`                       | Register `resize.router`, add OpenAPI tag       |
| `frontend/src/types/index.ts`               | Add `ResizeImageOptions` interface              |
| `frontend/src/services/api.ts`              | Add `resizeImage()` function                    |
| `frontend/src/App.tsx`                       | Add resize mode toggle + ResizeOptions panel    |

---

## Key Design Decisions

1. **Separate router** (`/api/resize/image`) rather than overloading `/api/compress/image`
   — keeps endpoints single-responsibility and easier to test.

2. **Aspect-ratio lock is a frontend concern** — the server always receives explicit
   `width` and `height`. The frontend calculates the locked dimension before sending.

3. **Resampling algorithm exposed** — power users can pick Lanczos (best quality),
   Bilinear (faster), or Nearest (pixel-art).

4. **Re-use the job system** — resize jobs appear in the same job list, with
   `media_type = "image"` and a new field or tag to distinguish them from compressions.
