# TinyMedia — Video & Image Compression Web App

## Project Overview

A local web application that compresses videos and images to significantly smaller file sizes while preserving acceptable quality. Users upload media via a React frontend, a Python backend processes the files using FFmpeg (video) and Pillow (images), and the compressed results are returned for download.

---

## Architecture Diagram

```
┌─────────────────────────────────────┐
│           React + Vite (FE)         │
│  ┌───────────┐  ┌────────────────┐  │
│  │  Upload    │  │  Preview &     │  │
│  │  Dropzone  │  │  Download      │  │
│  └─────┬─────┘  └───────▲────────┘  │
│        │                 │           │
│  ┌─────▼─────────────────┴────────┐  │
│  │     API Service (Axios)        │  │
│  └─────┬─────────────────▲────────┘  │
└────────┼─────────────────┼──────────┘
         │  HTTP/REST       │
         │  (multipart)     │  (file download / JSON)
┌────────▼─────────────────┴──────────┐
│         FastAPI (Python BE)          │
│  ┌──────────────┐ ┌──────────────┐  │
│  │ /api/compress │ │ /api/status  │  │
│  │   /video      │ │   /{job_id}  │  │
│  │   /image      │ │              │  │
│  └──────┬───────┘ └──────▲───────┘  │
│         │                │           │
│  ┌──────▼────────────────┴───────┐  │
│  │      Task Queue (in-process)  │  │
│  │      asyncio background tasks │  │
│  └──────┬────────────────▲───────┘  │
│         │                │           │
│  ┌──────▼──────┐  ┌─────┴────────┐  │
│  │  FFmpeg     │  │  Pillow /    │  │
│  │  (video)    │  │  (image)     │  │
│  └─────────────┘  └──────────────┘  │
└──────────────────────────────────────┘
         │
    ┌────▼────┐
    │  /tmp/  │   ← temp upload & output storage
    │  media/ │
    └─────────┘
```

---

## Tech Stack

| Layer      | Technology          | Version   | Purpose                                  |
| ---------- | ------------------- | --------- | ---------------------------------------- |
| Frontend   | React               | 18+       | UI framework                             |
| Frontend   | Vite                | 5+        | Build tool & dev server                  |
| Frontend   | TypeScript          | 5+        | Type safety                              |
| Frontend   | Tailwind CSS        | 3+        | Utility-first styling                    |
| Frontend   | Axios               | 1.7+      | HTTP client with upload progress         |
| Backend    | Python              | 3.11+     | Runtime                                  |
| Backend    | FastAPI             | 0.110+    | Async web framework                      |
| Backend    | Uvicorn             | 0.29+     | ASGI server                              |
| Backend    | FFmpeg              | 6+        | Video transcoding & compression          |
| Backend    | ffmpeg-python       | 0.2+      | Pythonic FFmpeg wrapper                   |
| Backend    | Pillow              | 10+       | Image processing & compression           |
| Backend    | python-multipart    | 0.0.9+    | File upload parsing                      |

---

## Folder Structure (Final)

```
tiny/
├── plan/                        # Step-by-step implementation plans
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app entry point
│   │   ├── config.py            # App configuration / env vars
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── compress.py      # /api/compress/* endpoints
│   │   │   └── health.py        # /api/health endpoint
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── video_service.py # FFmpeg video compression logic
│   │   │   └── image_service.py # Pillow image compression logic
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   └── schemas.py       # Pydantic request/response models
│   │   ├── utils/
│   │   │   ├── __init__.py
│   │   │   ├── file_utils.py    # File I/O helpers
│   │   │   └── media_utils.py   # Media probing / metadata
│   │   └── tasks/
│   │       ├── __init__.py
│   │       └── processor.py     # Background task manager
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_video.py
│   │   ├── test_image.py
│   │   └── conftest.py
│   ├── media/                   # Temp upload/output directory (gitignored)
│   ├── requirements.txt
│   ├── pyproject.toml
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── vite-env.d.ts
│   │   ├── components/
│   │   │   ├── Layout.tsx
│   │   │   ├── UploadZone.tsx
│   │   │   ├── CompressionOptions.tsx
│   │   │   ├── ProgressBar.tsx
│   │   │   ├── ResultCard.tsx
│   │   │   └── FileList.tsx
│   │   ├── hooks/
│   │   │   ├── useUpload.ts
│   │   │   └── useCompression.ts
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── types/
│   │   │   └── index.ts
│   │   └── utils/
│   │       └── format.ts
│   ├── public/
│   ├── index.html
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── tsconfig.json
│   ├── tsconfig.node.json
│   ├── vite.config.ts
│   └── package.json
├── .gitignore
└── README.md
```

---

## Implementation Steps

| Step | Plan File                    | Description                                      |
| ---- | ---------------------------- | ------------------------------------------------ |
| 1    | `01-project-setup.md`        | Repo init, folder scaffolding, tooling configs    |
| 2    | `02-backend-core.md`         | FastAPI app, config, CORS, health check           |
| 3    | `03-backend-video.md`        | Video compression service (FFmpeg)                |
| 4    | `04-backend-image.md`        | Image compression service (Pillow)                |
| 5    | `05-backend-api.md`          | REST endpoints, file upload, background tasks     |
| 6    | `06-frontend-setup.md`       | Vite + React + TS + Tailwind scaffolding          |
| 7    | `07-frontend-components.md`  | UI components: upload, options, progress, results |
| 8    | `08-frontend-api.md`         | API integration, hooks, error handling            |
| 9    | `09-testing.md`              | Backend unit tests, frontend smoke tests          |
| 10   | `10-run-and-deploy.md`       | Local run instructions, optional Docker            |

---

## Key Design Decisions

1. **FastAPI over Flask** — Native async, auto-generated OpenAPI docs, Pydantic validation, better performance for file I/O.
2. **Background tasks** — Video compression is slow; we use FastAPI `BackgroundTasks` + an in-memory job store so the UI can poll progress.
3. **FFmpeg CLI via ffmpeg-python** — More reliable than pure-Python video codecs; supports every format.
4. **Pillow for images** — Battle-tested, supports JPEG/PNG/WebP quality tuning, resize, strip metadata.
5. **Tailwind CSS** — Rapid UI development without touching CSS files; consistent design tokens.
6. **No external queue (Redis/Celery)** — Keeps it simple for local use. The in-process asyncio approach is sufficient.
