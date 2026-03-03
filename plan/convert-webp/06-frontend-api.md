# Step 6 — Frontend API: `convertToWebp()`

## Goal

Add a `convertToWebp()` function to `frontend/src/services/api.ts` that POSTs a
file and conversion options to `POST /api/convert/webp` and returns a `Job`.

---

## File to modify

**`frontend/src/services/api.ts`** — append after the `resizeImage()` function.

---

## Import additions

Import the new `ConvertWebpOptions` type that was added in Step 5:

```typescript
// Before
import type {
  Job, HealthStatus,
  CompressVideoOptions, CompressImageOptions,
  ResizeImageOptions,
} from "@/types";

// After
import type {
  Job, HealthStatus,
  CompressVideoOptions, CompressImageOptions,
  ResizeImageOptions,
  ConvertWebpOptions,
} from "@/types";
```

---

## Function to add

```typescript
// === Convert to WebP ===

/**
 * Convert an image to WebP format.
 *
 * Sends a multipart/form-data POST to /api/convert/webp.
 * Returns a Job in PENDING state; poll /api/status/{job_id} for completion.
 *
 * @param file       - The source image File object
 * @param options    - Conversion settings (quality, lossless, metadata, animation)
 * @param onProgress - Optional upload progress callback
 */
export async function convertToWebp(
  file: File,
  options: ConvertWebpOptions,
  onProgress?: (event: AxiosProgressEvent) => void,
): Promise<Job> {
  const formData = new FormData();
  formData.append("file",                file);
  formData.append("quality",             String(options.quality));
  formData.append("lossless",            String(options.lossless));
  formData.append("strip_metadata",      String(options.strip_metadata));
  formData.append("preserve_animation",  String(options.preserve_animation));

  const { data } = await client.post<Job>("/convert/webp", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: onProgress,
  });
  return data;
}
```

---

## Notes

### Boolean → string conversion

`FormData.append()` only accepts strings and Blob values. Booleans must be
explicitly converted with `String()` so that the server receives `"true"` /
`"false"` and not `"[object Boolean]"`.

### `quality` is always included

Even when `lossless === true`, the quality field is sent. The backend service
ignores it when `lossless=True`, so including it simplifies the client logic
(no conditional append).

### Reuse of the same `client` instance

`convertToWebp` uses the same `axios` instance (`client`) configured in `api.ts`
with the base URL `/api` and a 10-minute timeout. For large GIF files this is
important — the existing timeout prevents premature cancellation.

### Return type is `Job`

The backend returns a `JobResponse` that maps 1-to-1 to the existing `Job`
TypeScript interface. No new response type is needed.

---

## Full resulting `api.ts` structure (outline)

```typescript
// Health
export async function checkHealth(): Promise<HealthStatus>

// Video Compression
export async function compressVideo(…): Promise<Job>

// Image Compression
export async function compressImage(…): Promise<Job>

// Image Resize
export async function resizeImage(…): Promise<Job>

// Convert to WebP              ← NEW
export async function convertToWebp(…): Promise<Job>
```
