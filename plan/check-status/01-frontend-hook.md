# Step 1 — Frontend Hook: `useHealthCheck`

## Goal

Create a custom React hook that calls `GET /api/health` once when the app mounts,
exposes loading / success / error state, and can be consumed by `App.tsx` to
conditionally render a loading screen or status alert.

---

## File to create

**`frontend/src/hooks/useHealthCheck.ts`**

---

## Hook interface

```typescript
interface UseHealthCheckReturn {
  /** True while the health API call is in-flight */
  isLoading: boolean;

  /** The health response once available, or null */
  healthStatus: HealthStatus | null;

  /** An error message if the API call failed (network error / timeout) */
  error: string | null;

  /** Whether FFmpeg is confirmed available (false if unknown or missing) */
  ffmpegAvailable: boolean;

  /** Re-trigger the health check manually (e.g. after user clicks "Retry") */
  retry: () => void;
}
```

---

## Implementation

```typescript
import { useState, useEffect, useCallback } from "react";
import { checkHealth } from "@/services/api";
import type { HealthStatus } from "@/types";

export function useHealthCheck(): UseHealthCheckReturn {
  const [isLoading, setIsLoading] = useState(true);
  const [healthStatus, setHealthStatus] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchHealth = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const status = await checkHealth();
      setHealthStatus(status);
    } catch (err: unknown) {
      const message =
        err instanceof Error ? err.message : "Unknown error";
      setError(
        `Cannot reach the server — please make sure the backend is running. (${message})`
      );
      setHealthStatus(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchHealth();
  }, [fetchHealth]);

  const ffmpegAvailable = healthStatus?.ffmpeg ?? false;

  return { isLoading, healthStatus, error, ffmpegAvailable, retry: fetchHealth };
}
```

---

## Design decisions

| Decision                            | Rationale                                                                  |
|-------------------------------------|----------------------------------------------------------------------------|
| `useCallback` for `fetchHealth`     | Stable reference so the `useEffect` dependency array is correct            |
| `retry` exposed                     | Lets us add a "Retry" button in the error alert without a page reload      |
| `isLoading` starts as `true`        | The very first render should show the loading state — no flash of content  |
| Catches all errors from `checkHealth` | Network failures, CORS issues, or backend down all produce a user-friendly message |
| `ffmpegAvailable` derived           | Convenience boolean — avoids `healthStatus?.ffmpeg ?? false` everywhere    |

---

## Existing code reused

- **`checkHealth()`** from `frontend/src/services/api.ts` — already does `client.get<HealthStatus>("/health")`.
- **`HealthStatus`** type from `frontend/src/types/index.ts` — already defines `{ status: string; ffmpeg: boolean }`.

No new API functions or types need to be created for this step.

---

## Validation checklist

- [ ] Hook compiles with zero TypeScript errors.
- [ ] On mount, `isLoading` is `true`, then becomes `false` after the API responds.
- [ ] When the backend is running: `healthStatus` is populated, `error` is `null`.
- [ ] When the backend is stopped: `error` is a string, `healthStatus` is `null`.
- [ ] Calling `retry()` re-triggers the fetch cycle.
