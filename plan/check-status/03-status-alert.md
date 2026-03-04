# Step 3 — Component: `StatusAlert`

## Goal

Create a dismissible alert banner that appears at the top of the page to warn
users about missing FFmpeg or an unreachable backend. The component supports two
severity levels (`warning` and `error`) and an optional retry action.

---

## File to create

**`frontend/src/components/StatusAlert.tsx`**

---

## Props interface

```typescript
interface StatusAlertProps {
  /** "warning" for missing FFmpeg (amber), "error" for backend unreachable (red) */
  severity: "warning" | "error";

  /** The alert message text */
  message: string;

  /** If provided, shows a "Retry" button that calls this function */
  onRetry?: () => void;

  /** If provided, shows a close "×" button that calls this function */
  onDismiss?: () => void;
}
```

---

## Implementation

```tsx
import React from "react";

interface StatusAlertProps {
  severity: "warning" | "error";
  message: string;
  onRetry?: () => void;
  onDismiss?: () => void;
}

const severityStyles = {
  warning: {
    container: "bg-yellow-900/60 border-yellow-600 text-yellow-200",
    icon: "⚠️",
    retryBtn: "text-yellow-300 hover:text-yellow-100",
    closeBtn: "text-yellow-400 hover:text-yellow-200",
  },
  error: {
    container: "bg-red-900/60 border-red-600 text-red-200",
    icon: "❌",
    retryBtn: "text-red-300 hover:text-red-100",
    closeBtn: "text-red-400 hover:text-red-200",
  },
};

export function StatusAlert({
  severity,
  message,
  onRetry,
  onDismiss,
}: StatusAlertProps) {
  const styles = severityStyles[severity];

  return (
    <div
      className={`flex items-center gap-3 px-4 py-3 mb-4 rounded-lg border ${styles.container}`}
      role="alert"
    >
      {/* Icon */}
      <span className="text-lg flex-shrink-0" aria-hidden="true">
        {styles.icon}
      </span>

      {/* Message */}
      <p className="flex-1 text-sm font-medium">{message}</p>

      {/* Retry button (optional) */}
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className={`text-sm font-semibold underline ${styles.retryBtn}`}
        >
          Retry
        </button>
      )}

      {/* Dismiss button (optional) */}
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className={`text-lg leading-none ${styles.closeBtn}`}
          aria-label="Dismiss alert"
        >
          ×
        </button>
      )}
    </div>
  );
}
```

---

## Design decisions

| Decision                        | Rationale                                                                    |
|---------------------------------|------------------------------------------------------------------------------|
| Two severity levels             | `warning` = FFmpeg missing (amber, non-critical), `error` = backend down (red, critical) |
| `role="alert"`                  | Accessibility: screen readers announce the alert immediately                 |
| Semi-transparent backgrounds    | `bg-yellow-900/60` blends with the dark app theme                            |
| Dismiss is optional             | FFmpeg warning should be dismissible (user may only work with images), but backend error should persist |
| Retry is optional               | Only makes sense for the backend-unreachable case                            |
| Emoji icons                     | Lightweight, no icon library dependency; can be swapped for SVGs later       |

---

## Usage examples

### FFmpeg missing (warning, dismissible)

```tsx
<StatusAlert
  severity="warning"
  message="FFmpeg is not installed on the server. Video compression and conversion features will not work."
  onDismiss={() => setDismissed(true)}
/>
```

### Backend unreachable (error, with retry)

```tsx
<StatusAlert
  severity="error"
  message="Cannot reach the server. Please make sure the backend is running on port 8000."
  onRetry={retry}
/>
```

---

## Visual specification

### Warning variant
```
┌─────────────────────────────────────────────────────────────────┐
│ ⚠️  FFmpeg is not installed — video features will not work.  [×]│
│     amber background · yellow border · yellow text              │
└─────────────────────────────────────────────────────────────────┘
```

### Error variant
```
┌─────────────────────────────────────────────────────────────────┐
│ ❌  Cannot reach the server.  [Retry]                           │
│     red background · red border · red text                      │
└─────────────────────────────────────────────────────────────────┘
```

---

## Validation checklist

- [ ] Warning variant renders with amber/yellow styling.
- [ ] Error variant renders with red styling.
- [ ] `role="alert"` is present on the root element.
- [ ] "Retry" button appears only when `onRetry` is provided.
- [ ] "×" close button appears only when `onDismiss` is provided.
- [ ] Clicking "Retry" calls the `onRetry` callback.
- [ ] Clicking "×" calls the `onDismiss` callback.
- [ ] Component is horizontally flexible (fills container width).
