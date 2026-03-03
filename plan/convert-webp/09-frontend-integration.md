# Step 9 — Frontend Integration: Wire into `App.tsx`

## Goal

Integrate `WebpOptions` and `useWebpConvert` into `App.tsx` so the WebP conversion
feature is accessible from the main UI alongside the existing Compress and Resize
modes.

---

## File to modify

**`frontend/src/App.tsx`**

---

## Current `AppMode` type

```typescript
type AppMode = "compress" | "resize";
```

---

## Changes required

### 1. Expand `AppMode`

```typescript
// Before
type AppMode = "compress" | "resize";

// After
type AppMode = "compress" | "resize" | "webp";
```

### 2. Import new component and hook

```typescript
// Add to existing imports
import { WebpOptions } from "./components/WebpOptions";
import type { WebpFormOptions } from "./components/WebpOptions";
import { useWebpConvert } from "./hooks/useWebpConvert";
import type { ConvertWebpOptions } from "./types";
```

### 3. Add `webpOptions` state

Inside `function App()`, alongside the existing `resizeOptions` state:

```typescript
const [webpOptions, setWebpOptions] = useState<WebpFormOptions>({
  quality: 80,
  lossless: false,
  stripMetadata: true,
  preserveAnimation: true,
});
```

### 4. Instantiate the hook

```typescript
const webp = useWebpConvert();
```

### 5. Detect GIF input

Add a derived boolean that checks whether the first selected file is a GIF.
Place this alongside the existing `getMediaType` helper calls:

```typescript
const isGif = selectedFiles.length > 0
  && selectedFiles[0].type === "image/gif";
```

### 6. Add a map function for options

Map `WebpFormOptions` (UI names) to `ConvertWebpOptions` (API names):

```typescript
function toApiWebpOpts(ui: WebpFormOptions): ConvertWebpOptions {
  return {
    quality: ui.quality,
    lossless: ui.lossless,
    strip_metadata: ui.stripMetadata,
    preserve_animation: ui.preserveAnimation,
  };
}
```

### 7. Handle mode tab switch

In the mode selector JSX (the tab row that currently shows "Compress" and "Resize"),
add a third tab:

```tsx
<button
  className={`mode-tab ${mode === "webp" ? "mode-tab--active" : ""}`}
  onClick={() => setMode("webp")}
>
  Convert to WebP
</button>
```

### 8. Add `WebpOptions` panel to the conditional render block

The current options rendering block looks like:

```tsx
{mode === "compress" && mediaType && (
  <CompressionOptions … />
)}
{mode === "resize" && mediaType === "image" && (
  <ResizeOptions … />
)}
```

Add:

```tsx
{mode === "webp" && mediaType === "image" && (
  <WebpOptions
    options={webpOptions}
    onChange={setWebpOptions}
    onSubmit={() => webp.convertFiles(selectedFiles, toApiWebpOpts(webpOptions))}
    isProcessing={webp.isProcessing}
    isGif={isGif}
  />
)}
```

### 9. Include WebP jobs in the job list / result cards

The existing `<FileList>` and `<ResultCard>` components receive a `jobs` array.
Update the combined jobs list to include `webp.jobs`:

```tsx
// Before (example pattern)
const allJobs = [...jobs, ...resize.jobs];

// After
const allJobs = [...jobs, ...resize.jobs, ...webp.jobs];
```

If the app currently renders each hook's jobs separately, add a new section
for `webp.jobs` following the same pattern:

```tsx
{webp.jobs.length > 0 && (
  <section>
    <h2>WebP Conversions</h2>
    {webp.jobs.map((job) => (
      <ResultCard
        key={job.job_id}
        job={job}
        onRemove={() => webp.removeJob(job.job_id)}
      />
    ))}
  </section>
)}
```

### 10. Upload progress for WebP mode

In the `<ProgressBar>` render, include `webp.uploadProgress` as an additional
source when mode is `"webp"`:

```tsx
{(isProcessing || resize.isProcessing || webp.isProcessing) && (
  <ProgressBar
    progress={
      mode === "compress" ? uploadProgress
      : mode === "resize" ? resize.uploadProgress
      : webp.uploadProgress
    }
  />
)}
```

---

## State initialisation defaults

| State variable    | Initial value                        | Rationale                              |
|-------------------|--------------------------------------|----------------------------------------|
| `webpOptions.quality` | `80`                           | Industry standard sweet-spot           |
| `webpOptions.lossless` | `false`                       | Lossy by default; smaller output       |
| `webpOptions.stripMetadata` | `true`                  | Privacy-safe default                   |
| `webpOptions.preserveAnimation` | `true`            | Non-destructive default for GIFs       |

---

## UploadZone acceptance for WebP mode

The existing `<UploadZone>` accepts images when `mediaType` determination is based
on `file.type.startsWith("image")`. GIF, PNG, JPEG, and BMP all satisfy this.
No change to `UploadZone` is needed.

---

## Mode-specific user feedback

When `mode === "webp"` but the user uploads a **video**, show a contextual warning
(not an error — just a hint to switch mode):

```tsx
{mode === "webp" && mediaType === "video" && (
  <p className="hint-warning">
    WebP conversion is for images only. Switch to Compress to process videos.
  </p>
)}
```

---

## Summary of `App.tsx` additions

| Change                          | Lines affected (approx.)            |
|---------------------------------|-------------------------------------|
| `AppMode` type                  | +1 value                            |
| Imports (component + hook)      | +4 lines                            |
| `webpOptions` state             | +6 lines                            |
| `webp` hook instantiation       | +1 line                             |
| `isGif` derived boolean         | +2 lines                            |
| `toApiWebpOpts()` helper        | +6 lines                            |
| Mode tab JSX                    | +4 lines                            |
| `WebpOptions` panel             | +8 lines                            |
| Jobs display section            | +10 lines                           |
| ProgressBar update              | +3 lines                            |
| Video-uploaded-in-webp-mode hint| +5 lines                            |
