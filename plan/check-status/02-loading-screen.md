# Step 2 — Component: `LoadingScreen`

## Goal

Create a full-screen overlay component that is displayed while the health check API
call is in-flight. It provides visual feedback so the user knows the app is
initialising rather than broken.

---

## File to create

**`frontend/src/components/LoadingScreen.tsx`**

---

## Props interface

```typescript
interface LoadingScreenProps {
  /** Optional message to display below the spinner. Default: "Checking server status…" */
  message?: string;
}
```

---

## Implementation

```tsx
import React from "react";

interface LoadingScreenProps {
  message?: string;
}

export function LoadingScreen({
  message = "Checking server status…",
}: LoadingScreenProps) {
  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-gray-950">
      {/* Animated spinner */}
      <div
        className="w-12 h-12 rounded-full border-4 border-gray-700 border-t-blue-500 animate-spin"
        role="status"
        aria-label="Loading"
      />
      {/* Status message */}
      <p className="mt-4 text-gray-400 text-sm tracking-wide">{message}</p>
    </div>
  );
}
```

---

## Design decisions

| Decision                        | Rationale                                                               |
|---------------------------------|-------------------------------------------------------------------------|
| `fixed inset-0 z-50`           | Covers the entire viewport, above all other content                     |
| `bg-gray-950`                   | Matches the app's dark background — no flash of white                   |
| Tailwind `animate-spin`         | Uses existing Tailwind utility — no custom CSS or keyframes needed      |
| `border-t-blue-500`             | Accent matches the app's blue primary colour                            |
| `role="status"` + `aria-label`  | Accessibility: screen readers announce the loading state                |
| Default message prop            | Keeps the component reusable for other loading scenarios                |

---

## Visual specification

```
┌─────────────────────────────────────┐
│                                     │
│                                     │
│             ┌──────┐                │
│             │  ○   │  (spinner)     │
│             └──────┘                │
│      Checking server status…        │
│                                     │
│                                     │
└─────────────────────────────────────┘
  Full viewport · dark background · centered
```

---

## Validation checklist

- [ ] Component renders as a full-screen overlay with a spinner.
- [ ] The spinner animates smoothly (CSS `animate-spin`).
- [ ] The message text is visible and centred below the spinner.
- [ ] The component is accessible — screen reader announces loading state.
- [ ] No flash of underlying content is visible through the overlay.
- [ ] Custom `message` prop overrides the default text.
