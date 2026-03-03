# Step 6 — Frontend API: `resizeImage()`

## Goal

Add a `resizeImage()` function to the API service layer so the frontend can
call `POST /api/resize/image` with upload progress tracking.

---

## File to modify

**`frontend/src/services/api.ts`** — add after the `compressImage` function.

---

## Function implementation

```typescript
// === Image Resize ===

export async function resizeImage(
  file: File,
  options: ResizeImageOptions,
  onProgress?: (event: AxiosProgressEvent) => void,
): Promise<Job> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("width", String(options.width));
  formData.append("height", String(options.height));
  formData.append("maintain_aspect_ratio", String(options.maintain_aspect_ratio));
  formData.append("resample", options.resample);
  if (options.output_format) {
    formData.append("output_format", options.output_format);
  }

  const { data } = await client.post<Job>("/resize/image", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: onProgress,
  });
  return data;
}
```

---

## Import addition

Add `ResizeImageOptions` to the type import at the top of `api.ts`:

```typescript
import type {
  Job, HealthStatus,
  CompressVideoOptions, CompressImageOptions,
  ResizeImageOptions,                          // ← add
} from "@/types";
```

---

## Notes

- `width` and `height` are converted to strings via `String()` because
  `FormData.append()` only accepts strings or Blobs.
- `maintain_aspect_ratio` is serialized as `"true"` / `"false"` — the
  backend parses this correctly.
- `output_format` is only appended when non-null so the backend falls
  back to the source format.
- The function signature mirrors `compressImage` / `compressVideo` for
  consistency, making it easy for hooks to call any of them the same way.
