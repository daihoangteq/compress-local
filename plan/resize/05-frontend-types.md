# Step 5 — Frontend Types: `ResizeImageOptions`

## Goal

Add TypeScript types for the resize feature so that the API service and UI
components have a shared, type-safe contract.

---

## File to modify

**`frontend/src/types/index.ts`** — append at the end.

---

## Types to add

```typescript
/** Resampling algorithm for image resize */
export type ResampleFilter = "lanczos" | "bilinear" | "nearest";

/** Options sent to POST /api/resize/image */
export interface ResizeImageOptions {
  width: number;
  height: number;
  maintain_aspect_ratio: boolean;
  resample: ResampleFilter;
  output_format: string | null;
}
```

---

## Why these types

| Type                  | Purpose                                                       |
|-----------------------|---------------------------------------------------------------|
| `ResampleFilter`      | Constrains the resample dropdown to valid server values       |
| `ResizeImageOptions`  | 1-to-1 map to the form fields the backend expects             |

The `maintain_aspect_ratio` field is a boolean here — the API service will
convert it to `"true"` / `"false"` string when building the `FormData`,
because multipart forms only transmit strings.

---

## No new `Job` changes needed

The resize response uses the same `JobResponse` shape as compress, so the
existing `Job` interface already covers it.
