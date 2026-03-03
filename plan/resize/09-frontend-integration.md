# Step 9 — Frontend Integration: Wire Into `App.tsx`

## Goal

Add a **mode switcher** (Compress / Resize) to `App.tsx` so users can toggle
between the existing compression workflow and the new resize workflow.
When in resize mode, show `ResizeOptions` instead of `CompressionOptions`,
and call `useResize` instead of `useCompression`.

---

## File to modify

**`frontend/src/App.tsx`**

---

## UI change overview

```
┌──────────────────────────────────────────────┐
│  [ Compress ]  [ Resize ]   ← mode tabs      │
├──────────────────────────────────────────────┤
│  UploadZone                                  │
│  FileList                                    │
│                                              │
│  (if compress mode)                          │
│    CompressionOptions                        │
│    [Compress] button                         │
│                                              │
│  (if resize mode)                            │
│    ResizeOptions                             │
│    [Resize] button                           │
│                                              │
│  ProgressBar                                 │
│  ResultCards (from both hooks)               │
└──────────────────────────────────────────────┘
```

---

## Key changes

### 1. New state: `mode`

```typescript
type AppMode = "compress" | "resize";
const [mode, setMode] = useState<AppMode>("compress");
```

### 2. New state: `resizeOptions` and `imageDimensions`

```typescript
import { ResizeFormOptions } from "./components/ResizeOptions";

const [resizeOptions, setResizeOptions] = useState<ResizeFormOptions>({
  width: 800,
  height: 600,
  maintainAspectRatio: false,
  resample: "Lanczos",
  format: "Keep original",
});

const [imageDimensions, setImageDimensions] = useState({ width: 0, height: 0 });
```

### 3. Read image dimensions on file select

```typescript
async function handleFiles(files: File[]) {
  setSelectedFiles(files);
  if (files.length && files[0].type.startsWith("image/")) {
    const dims = await readImageDimensions(files[0]);
    setImageDimensions(dims);
    // Pre-fill resize inputs with original dimensions
    setResizeOptions(prev => ({
      ...prev,
      width: dims.width,
      height: dims.height,
    }));
  } else {
    setImageDimensions({ width: 0, height: 0 });
  }
}
```

### 4. `useResize` hook

```typescript
const resize = useResize();
```

### 5. Resize handler

```typescript
async function handleResize() {
  if (!selectedFiles.length) return;
  const file = selectedFiles[0];

  const formatMap: Record<string, string | null> = {
    "Keep original": null,
    JPEG: "jpeg",
    PNG: "png",
    WebP: "webp",
  };

  await resize.resizeFile(file, {
    width: resizeOptions.width,
    height: resizeOptions.height,
    maintain_aspect_ratio: resizeOptions.maintainAspectRatio,
    resample: resizeOptions.resample.toLowerCase() as ResizeImageOptions["resample"],
    output_format: formatMap[resizeOptions.format],
  });
  setSelectedFiles([]);
}
```

### 6. Mode tabs in JSX

```tsx
<div className="flex gap-2 mb-4">
  <button
    className={`px-4 py-2 rounded font-semibold ${
      mode === "compress" ? "bg-blue-600 text-white" : "bg-gray-700 text-gray-300"
    }`}
    onClick={() => setMode("compress")}
  >
    Compress
  </button>
  <button
    className={`px-4 py-2 rounded font-semibold ${
      mode === "resize" ? "bg-blue-600 text-white" : "bg-gray-700 text-gray-300"
    }`}
    onClick={() => setMode("resize")}
  >
    Resize
  </button>
</div>
```

### 7. Conditional rendering

```tsx
{mode === "compress" && (
  <>
    <CompressionOptions … />
    <button onClick={handleCompress}>Compress</button>
  </>
)}

{mode === "resize" && mediaType === "image" && (
  <>
    <ResizeOptions
      originalWidth={imageDimensions.width}
      originalHeight={imageDimensions.height}
      options={resizeOptions}
      onChange={opts => setResizeOptions(prev => ({ ...prev, ...opts }))}
    />
    <button onClick={handleResize}>Resize</button>
  </>
)}

{mode === "resize" && mediaType === "video" && (
  <p className="text-yellow-400 mb-4">
    Resize is only available for images. Switch to Compress for videos.
  </p>
)}
```

### 8. Merge job results

Both `useCompression().jobs` and `useResize().jobs` are rendered:

```tsx
{[...resize.jobs, ...jobs].map(job => (
  <ResultCard key={job.job_id} job={job} onRemove={() => …} />
))}
```

---

## Helper: `readImageDimensions`

Add at the top of `App.tsx` (or in a utils file):

```typescript
function readImageDimensions(file: File): Promise<{ width: number; height: number }> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new window.Image();
    img.onload = () => {
      resolve({ width: img.naturalWidth, height: img.naturalHeight });
      URL.revokeObjectURL(url);
    };
    img.onerror = reject;
    img.src = url;
  });
}
```

---

## Disabled states

| State                                  | Compress btn | Resize btn |
|----------------------------------------|--------------|------------|
| No files selected                      | disabled     | disabled   |
| Compression in progress                | disabled     | disabled   |
| Resize in progress                     | disabled     | disabled   |
| Video selected + resize mode           | hidden       | hidden (message shown) |
| Image selected + resize mode           | hidden       | enabled    |
