# Step 6 — Testing

## Goal

Verify the health-check loading flow works end-to-end across all scenarios.
This includes a manual QA checklist and optional unit/integration test outlines.

---

## Manual QA Checklist

### Scenario 1: Backend running, FFmpeg installed

| Step | Action                                   | Expected result                                                |
|------|------------------------------------------|----------------------------------------------------------------|
| 1    | Start backend (`uvicorn app.main:app`)   | Server starts on port 8000                                     |
| 2    | Start frontend (`npm run dev`)           | Vite dev server on port 51111                                  |
| 3    | Open `http://localhost:51111`            | Loading spinner appears ("Checking server status…")            |
| 4    | Wait ~200ms                              | Spinner disappears, app loads normally                         |
| 5    | Check header                             | Green dot, label reads "healthy"                               |
| 6    | Verify no alerts are visible             | No warning or error banners                                    |
| 7    | Test compress/resize/webp                | All features work as before                                    |

### Scenario 2: Backend running, FFmpeg NOT installed

| Step | Action                                               | Expected result                                       |
|------|------------------------------------------------------|-------------------------------------------------------|
| 1    | Temporarily rename/remove FFmpeg binary               | `which ffmpeg` returns nothing                        |
| 2    | Restart backend                                       | Health endpoint returns `{ ffmpeg: false }`            |
| 3    | Refresh browser                                       | Loading spinner → amber warning alert appears         |
| 4    | Read alert message                                    | "FFmpeg is not installed… video features will not work" |
| 5    | Check header                                          | Amber/yellow dot, label reads "degraded"              |
| 6    | Click "×" to dismiss alert                            | Alert disappears                                      |
| 7    | Test image compress/resize/webp                       | Image features still work                             |
| 8    | Attempt video compress                                | Backend returns an appropriate error (existing behaviour) |
| 9    | Refresh page                                          | Alert re-appears (not persisted across sessions)      |

### Scenario 3: Backend NOT running

| Step | Action                              | Expected result                                                 |
|------|-------------------------------------|-----------------------------------------------------------------|
| 1    | Stop the backend server             | Port 8000 is not listening                                      |
| 2    | Open / refresh `http://localhost:51111` | Loading spinner appears                                     |
| 3    | Wait for timeout                    | Spinner disappears, red error alert appears                     |
| 4    | Read alert message                  | "Cannot reach the server — please make sure the backend is running" |
| 5    | Check header                        | Red dot, label reads "error"                                    |
| 6    | Verify no "×" close button          | Error alert is not dismissible (only has "Retry")               |
| 7    | Start the backend                   | Server starts                                                   |
| 8    | Click "Retry" in the alert          | Loading spinner appears briefly, then app loads normally         |
| 9    | Verify green dot in header          | Status returns to "healthy"                                     |

### Scenario 4: Backend becomes unreachable mid-session

| Step | Action                              | Expected result                                                 |
|------|-------------------------------------|-----------------------------------------------------------------|
| 1    | Load app normally (backend up)      | App is healthy                                                  |
| 2    | Stop the backend                    | Port 8000 stops                                                 |
| 3    | Attempt a compress/resize action    | API call fails — existing error handling shows per-job error    |
| 4    | Note: health check does NOT re-run  | Alert does NOT appear automatically (only on mount/retry)       |

> **Note on Scenario 4:** The health check runs on mount only. If mid-session backend
> monitoring is wanted in the future, a periodic poll or WebSocket heartbeat can be
> added — that is out of scope for this feature.

---

## Optional Unit Tests

### `useHealthCheck` hook test (Vitest + React Testing Library)

**File:** `frontend/src/hooks/__tests__/useHealthCheck.test.ts`

```typescript
import { renderHook, waitFor } from "@testing-library/react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { useHealthCheck } from "../useHealthCheck";
import * as api from "@/services/api";

vi.mock("@/services/api");

describe("useHealthCheck", () => {
  beforeEach(() => {
    vi.resetAllMocks();
  });

  it("returns loading state initially", () => {
    vi.mocked(api.checkHealth).mockReturnValue(new Promise(() => {})); // never resolves
    const { result } = renderHook(() => useHealthCheck());
    expect(result.current.isLoading).toBe(true);
    expect(result.current.healthStatus).toBeNull();
    expect(result.current.error).toBeNull();
  });

  it("returns healthy status when API succeeds with ffmpeg", async () => {
    vi.mocked(api.checkHealth).mockResolvedValue({ status: "ok", ffmpeg: true });
    const { result } = renderHook(() => useHealthCheck());

    await waitFor(() => expect(result.current.isLoading).toBe(false));

    expect(result.current.healthStatus).toEqual({ status: "ok", ffmpeg: true });
    expect(result.current.ffmpegAvailable).toBe(true);
    expect(result.current.error).toBeNull();
  });

  it("returns degraded status when ffmpeg is false", async () => {
    vi.mocked(api.checkHealth).mockResolvedValue({ status: "ok", ffmpeg: false });
    const { result } = renderHook(() => useHealthCheck());

    await waitFor(() => expect(result.current.isLoading).toBe(false));

    expect(result.current.ffmpegAvailable).toBe(false);
    expect(result.current.error).toBeNull();
  });

  it("returns error when API call fails", async () => {
    vi.mocked(api.checkHealth).mockRejectedValue(new Error("Network Error"));
    const { result } = renderHook(() => useHealthCheck());

    await waitFor(() => expect(result.current.isLoading).toBe(false));

    expect(result.current.error).toContain("Cannot reach the server");
    expect(result.current.healthStatus).toBeNull();
    expect(result.current.ffmpegAvailable).toBe(false);
  });

  it("retry re-triggers the health check", async () => {
    vi.mocked(api.checkHealth)
      .mockRejectedValueOnce(new Error("Network Error"))
      .mockResolvedValueOnce({ status: "ok", ffmpeg: true });

    const { result } = renderHook(() => useHealthCheck());

    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.error).toBeTruthy();

    // Trigger retry
    result.current.retry();

    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.error).toBeNull();
    expect(result.current.ffmpegAvailable).toBe(true);
  });
});
```

### `StatusAlert` component test

**File:** `frontend/src/components/__tests__/StatusAlert.test.tsx`

```typescript
import { render, screen, fireEvent } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { StatusAlert } from "../StatusAlert";

describe("StatusAlert", () => {
  it("renders warning with correct message", () => {
    render(<StatusAlert severity="warning" message="FFmpeg missing" />);
    expect(screen.getByRole("alert")).toHaveTextContent("FFmpeg missing");
  });

  it("shows Retry button only when onRetry provided", () => {
    const { rerender } = render(
      <StatusAlert severity="error" message="Error" />
    );
    expect(screen.queryByText("Retry")).toBeNull();

    rerender(<StatusAlert severity="error" message="Error" onRetry={() => {}} />);
    expect(screen.getByText("Retry")).toBeInTheDocument();
  });

  it("calls onDismiss when × is clicked", () => {
    const onDismiss = vi.fn();
    render(
      <StatusAlert severity="warning" message="Test" onDismiss={onDismiss} />
    );
    fireEvent.click(screen.getByLabelText("Dismiss alert"));
    expect(onDismiss).toHaveBeenCalledOnce();
  });

  it("calls onRetry when Retry is clicked", () => {
    const onRetry = vi.fn();
    render(
      <StatusAlert severity="error" message="Test" onRetry={onRetry} />
    );
    fireEvent.click(screen.getByText("Retry"));
    expect(onRetry).toHaveBeenCalledOnce();
  });
});
```

---

## Backend test (already covered)

The existing `GET /api/health` endpoint is already tested via the backend test suite.
No new backend tests are needed since no backend code is being modified.

Verify with:

```bash
cd backend
pytest tests/ -v -k "health"
```

---

## Summary of test coverage

| Area                    | Type     | Coverage                                |
|-------------------------|----------|-----------------------------------------|
| `useHealthCheck` hook   | Unit     | Loading, success, degraded, error, retry |
| `StatusAlert` component | Unit     | Rendering, callbacks, conditional buttons |
| `LoadingScreen`         | Visual   | QA checklist (simple component)          |
| `Layout` update         | Visual   | QA checklist (prop-driven)               |
| `App.tsx` integration   | Manual   | 4 end-to-end scenarios                   |
| Backend `/api/health`   | Existing | Already covered in `tests/test_api.py`   |
