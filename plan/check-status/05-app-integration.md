# Step 5 — Wire Everything into `App.tsx`

## Goal

Integrate the `useHealthCheck` hook, `LoadingScreen`, `StatusAlert`, and the updated
`Layout` into the main `App` component so users see a loading state on visit, an alert
if FFmpeg is missing or the backend is down, and a live health indicator in the header.

---

## File to modify

**`frontend/src/App.tsx`**

---

## Changes required

### 1. New imports (add at the top of the file)

```typescript
import { useHealthCheck } from "./hooks/useHealthCheck";
import { LoadingScreen } from "./components/LoadingScreen";
import { StatusAlert } from "./components/StatusAlert";
```

### 2. Call the hook inside `App()`

Add at the top of the `App` function body, alongside the other hooks:

```typescript
const {
  isLoading: healthLoading,
  healthStatus,
  error: healthError,
  ffmpegAvailable,
  retry: retryHealth,
} = useHealthCheck();

const [ffmpegAlertDismissed, setFfmpegAlertDismissed] = useState(false);
```

### 3. Early return: show `LoadingScreen` while checking

Immediately after the hook calls and before the existing `return (…)` block, add:

```tsx
// --- Loading gate ---
if (healthLoading) {
  return <LoadingScreen />;
}
```

This ensures **nothing** else renders until the health check completes.

### 4. Compute the `healthIndicator` value for `Layout`

```typescript
const healthIndicator = healthError
  ? "error"
  : ffmpegAvailable
    ? "healthy"
    : "degraded";
```

### 5. Pass `healthIndicator` to `Layout`

Change:
```tsx
<Layout>
```
To:
```tsx
<Layout healthIndicator={healthIndicator}>
```

### 6. Render alerts inside `Layout`, above existing content

Add immediately inside `<Layout …>`, before the mode toggle buttons:

```tsx
{/* Backend unreachable error */}
{healthError && (
  <StatusAlert
    severity="error"
    message={healthError}
    onRetry={retryHealth}
  />
)}

{/* FFmpeg missing warning (dismissible) */}
{!healthError && !ffmpegAvailable && !ffmpegAlertDismissed && (
  <StatusAlert
    severity="warning"
    message="FFmpeg is not installed on the server. Video compression and conversion features will not work."
    onDismiss={() => setFfmpegAlertDismissed(true)}
  />
)}
```

---

## Full diff overview

Below is a simplified before/after view of the key sections of `App.tsx`.

### Before (imports section — partial)

```tsx
import { useState } from "react";
import { Layout } from "./components/Layout";
// … other imports …
```

### After (imports section — partial)

```tsx
import { useState } from "react";
import { useHealthCheck } from "./hooks/useHealthCheck";
import { LoadingScreen } from "./components/LoadingScreen";
import { StatusAlert } from "./components/StatusAlert";
import { Layout } from "./components/Layout";
// … other imports unchanged …
```

### Before (inside `App()`)

```tsx
function App() {
  const [mode, setMode] = useState<AppMode>("compress");
  // … state & hooks …

  return (
    <Layout>
      <div className="flex gap-2 mb-4">
        {/* mode buttons */}
      </div>
      {/* … rest of UI … */}
    </Layout>
  );
}
```

### After (inside `App()`)

```tsx
function App() {
  const {
    isLoading: healthLoading,
    healthStatus,
    error: healthError,
    ffmpegAvailable,
    retry: retryHealth,
  } = useHealthCheck();
  const [ffmpegAlertDismissed, setFfmpegAlertDismissed] = useState(false);

  const [mode, setMode] = useState<AppMode>("compress");
  // … existing state & hooks unchanged …

  // --- Loading gate ---
  if (healthLoading) {
    return <LoadingScreen />;
  }

  const healthIndicator = healthError
    ? "error"
    : ffmpegAvailable
      ? "healthy"
      : "degraded";

  return (
    <Layout healthIndicator={healthIndicator}>
      {/* Backend error alert */}
      {healthError && (
        <StatusAlert
          severity="error"
          message={healthError}
          onRetry={retryHealth}
        />
      )}

      {/* FFmpeg missing warning */}
      {!healthError && !ffmpegAvailable && !ffmpegAlertDismissed && (
        <StatusAlert
          severity="warning"
          message="FFmpeg is not installed on the server. Video compression and conversion features will not work."
          onDismiss={() => setFfmpegAlertDismissed(true)}
        />
      )}

      <div className="flex gap-2 mb-4">
        {/* mode buttons — unchanged */}
      </div>
      {/* … rest of UI unchanged … */}
    </Layout>
  );
}
```

---

## Rendering logic flow

```
App mounts
  │
  ├── useHealthCheck fires → isLoading = true
  │   └── render <LoadingScreen />
  │
  ├── API responds (success)
  │   ├── healthStatus = { status:"ok", ffmpeg: true }
  │   │   └── render <Layout healthIndicator="healthy"> … (no alert)
  │   │
  │   └── healthStatus = { status:"ok", ffmpeg: false }
  │       └── render <Layout healthIndicator="degraded">
  │             └── <StatusAlert severity="warning" … />
  │
  └── API responds (error / timeout)
      └── render <Layout healthIndicator="error">
            └── <StatusAlert severity="error" … onRetry={…} />
```

---

## Important notes

- **No existing functionality is broken.** All existing state, hooks, and UI remain
  exactly as-is beneath the new loading gate and alerts.
- The `healthLoading` early return means none of the heavy component tree (upload zone,
  compression options, etc.) mounts until the backend is confirmed reachable.
- If the user later dismisses the FFmpeg warning, this only affects the current session.
  Reloading the page re-checks.

---

## Validation checklist

- [ ] App shows `LoadingScreen` on first visit before health API responds.
- [ ] After health check completes successfully with `ffmpeg: true`, no alerts shown, header dot is green.
- [ ] After health check completes with `ffmpeg: false`, amber warning alert shown, header dot is amber.
- [ ] Warning alert can be dismissed with the "×" button.
- [ ] When backend is stopped, red error alert shown with "Retry" button, header dot is red.
- [ ] Clicking "Retry" re-triggers the health check and shows loading state briefly.
- [ ] All existing compress/resize/webp functionality works unchanged after the loading gate.
