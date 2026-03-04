# FFmpeg Status Check on App Load — Overview

## Feature Summary

When a user visits TinyMedia, the app displays a **full-screen loading state** while it
calls the backend health endpoint (`GET /api/health`). Once the response arrives, the
loading state is dismissed. If FFmpeg is **not** installed on the server, a persistent
**alert banner** is shown at the top of the page warning the user that video features
will not work. If the backend itself is **unreachable**, a different error alert is
displayed.

---

## User Stories

| # | As a user I want to …                                                       | Acceptance criteria                                                                    |
|---|-----------------------------------------------------------------------------|----------------------------------------------------------------------------------------|
| 1 | See a loading indicator when I first open the app                           | A centered spinner + "Checking server status…" text is shown while the API call is in-flight |
| 2 | Be warned if FFmpeg is not installed                                        | An amber/yellow alert bar appears at the top: "FFmpeg is not installed — video compression will not work" |
| 3 | Be warned if the backend is unreachable                                     | A red alert bar appears: "Cannot reach the server — please make sure the backend is running" |
| 4 | Still use image-only features when FFmpeg is missing                         | The alert is dismissible / non-blocking; all image routes remain functional             |
| 5 | See the health indicator in the header reflect the real status               | The green dot in `Layout.tsx` header turns red/amber based on actual status              |

---

## Architecture

```
Frontend (React)                              Backend (FastAPI)
┌──────────────────────────────┐             ┌──────────────────────┐
│  App.tsx                     │  GET        │  /api/health          │
│  ┌────────────────────────┐  │ ──────────▶│  routers/health.py    │
│  │ useHealthCheck() hook  │  │             │  returns:             │
│  │  - loading: boolean    │  │  ◀──────────│  { status, ffmpeg }   │
│  │  - status: HealthStatus│  │  JSON       └──────────────────────┘
│  │  - error: string|null  │  │
│  └──────────┬─────────────┘  │
│             │                │
│  ┌──────────▼─────────────┐  │
│  │ LoadingScreen component│  │  (shown while loading === true)
│  └────────────────────────┘  │
│  ┌────────────────────────┐  │
│  │ StatusAlert component  │  │  (shown when ffmpeg===false OR error)
│  └────────────────────────┘  │
│  ┌────────────────────────┐  │
│  │ Layout.tsx (updated)   │  │  (header dot reflects real status)
│  └────────────────────────┘  │
└──────────────────────────────┘
```

### What already exists (no changes needed)

| Layer    | Item                                     | Notes                                                    |
|----------|------------------------------------------|----------------------------------------------------------|
| Backend  | `GET /api/health` in `routers/health.py` | Already returns `{ status: "ok", ffmpeg: bool }`         |
| Backend  | `HealthResponse` schema                  | Already defined in `models/schemas.py`                   |
| Frontend | `HealthStatus` type in `types/index.ts`  | Already matches `{ status: string; ffmpeg: boolean }`    |
| Frontend | `checkHealth()` in `services/api.ts`     | Already calls `GET /api/health` and returns typed result |

### What needs to be created / modified

| Layer    | Item                                        | Action   |
|----------|---------------------------------------------|----------|
| Frontend | `hooks/useHealthCheck.ts`                   | **New**  |
| Frontend | `components/LoadingScreen.tsx`              | **New**  |
| Frontend | `components/StatusAlert.tsx`                | **New**  |
| Frontend | `components/Layout.tsx`                     | **Modify** — accept health props, update header dot |
| Frontend | `App.tsx`                                   | **Modify** — call `useHealthCheck`, render loading/alert |

---

## Implementation Steps

| Step | Document                          | Summary                                                            |
|------|-----------------------------------|--------------------------------------------------------------------|
| 1    | `01-frontend-hook.md`             | `useHealthCheck` custom hook — calls API on mount, returns state   |
| 2    | `02-loading-screen.md`            | `LoadingScreen` component — full-screen spinner overlay            |
| 3    | `03-status-alert.md`              | `StatusAlert` component — dismissible warning/error banner         |
| 4    | `04-layout-update.md`             | Update `Layout.tsx` to accept health status and reflect it         |
| 5    | `05-app-integration.md`           | Wire everything into `App.tsx`                                     |
| 6    | `06-testing.md`                   | Manual QA checklist + optional unit tests                          |

---

## Files Created / Modified

### New files

| File                                           | Purpose                                      |
|------------------------------------------------|----------------------------------------------|
| `frontend/src/hooks/useHealthCheck.ts`         | Custom hook: call health API, manage state   |
| `frontend/src/components/LoadingScreen.tsx`    | Full-screen loading overlay component        |
| `frontend/src/components/StatusAlert.tsx`      | Dismissible alert banner component           |

### Modified files

| File                                    | Change                                                 |
|-----------------------------------------|--------------------------------------------------------|
| `frontend/src/components/Layout.tsx`    | Accept `healthStatus` prop, wire header indicator      |
| `frontend/src/App.tsx`                  | Call `useHealthCheck`, conditionally render components  |

---

## Out of Scope

- No backend changes required — the health endpoint already exists.
- No new API routes, schemas, or services.
- No changes to Docker configuration.
- This plan does **not** modify any existing functionality.
