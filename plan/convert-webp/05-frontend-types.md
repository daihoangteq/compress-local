# Step 5 — Frontend Types: `ConvertWebpOptions`

## Goal

Add TypeScript types for the convert-to-WebP feature so that the API service,
UI component, and hook share a single, type-safe contract.

---

## File to modify

**`frontend/src/types/index.ts`** — append after the `ResizeImageOptions` interface.

---

## Types to add

```typescript
// ── Convert to WebP ──────────────────────────────────────────────────────────

/**
 * Options sent to POST /api/convert/webp.
 * All fields map 1-to-1 to form fields accepted by the backend endpoint.
 */
export interface ConvertWebpOptions {
  /**
   * Lossy encoding quality 0–100.
   * Ignored when lossless is true.
   * Default: 80
   */
  quality: number;

  /**
   * Use lossless WebP encoding.
   * When true, the quality field is ignored.
   * Default: false
   */
  lossless: boolean;

  /**
   * Strip EXIF/XMP metadata from the output file.
   * Default: true
   */
  strip_metadata: boolean;

  /**
   * Produce animated WebP when the input is an animated GIF.
   * When false, only the first frame is converted.
   * Default: true
   */
  preserve_animation: boolean;
}
```

---

## Why these types

| Property              | Purpose                                                              |
|-----------------------|----------------------------------------------------------------------|
| `quality: number`     | A 0–100 integer; unlike compress which uses named presets            |
| `lossless: boolean`   | Exposed as a boolean here; API service converts to `"true"/"false"` |
| `strip_metadata`      | Boolean with a clear default; mirrors backend field                  |
| `preserve_animation`  | Boolean; only relevant for GIF inputs but always in the payload      |

### Form data serialization

The `convertToWebp()` function in `api.ts` (Step 6) is responsible for converting
booleans to strings when building `FormData`:

```typescript
formData.append("lossless",           String(options.lossless));
formData.append("strip_metadata",     String(options.strip_metadata));
formData.append("preserve_animation", String(options.preserve_animation));
```

This keeps the TypeScript types clean (booleans) while satisfying the multipart
form requirement that all values are strings.

---

## No changes to the `Job` interface

The WebP convert response uses the same `JobResponse` shape as compress and resize,
so the existing `Job` interface covers it without modification.

---

## No new `MediaType` or `JobStatus` variants

The WebP conversion operates on images — `media_type` will be `"image"`. No new
enum values are needed.
