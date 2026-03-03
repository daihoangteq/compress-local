# Step 8 — Frontend Hook: `useWebpConvert.ts`

## Goal

Create `frontend/src/hooks/useWebpConvert.ts` — a custom React hook that manages
all state and side effects for the WebP conversion flow. It encapsulates:

- Calling `convertToWebp()` from `api.ts`
- Upload progress tracking
- Job polling until `completed` or `failed`
- Auto-download of the converted WebP file
- Job list management (add / remove / clear)

The hook exposes a clean API surface to `App.tsx`, keeping all async logic out of
the component tree.

---

## File to create

**`frontend/src/hooks/useWebpConvert.ts`**

---

## Hook return shape

```typescript
interface UseWebpConvertReturn {
  jobs: Job[];
  isProcessing: boolean;
  uploadProgress: UploadProgress | null;
  convertFiles: (files: File[], options: ConvertWebpOptions) => Promise<void>;
  removeJob: (jobId: string) => void;
  clearAll: () => void;
}
```

---

## Full implementation

```typescript
import { useState, useCallback } from "react";
import type { AxiosProgressEvent } from "axios";
import { convertToWebp } from "@/services/api";
import { getJobStatus } from "@/services/api";
import type { Job, ConvertWebpOptions, UploadProgress } from "@/types";

const POLL_INTERVAL_MS = 1_500;
const MAX_POLL_ATTEMPTS = 120; // 120 × 1.5s = 3 min max wait

export function useWebpConvert() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<UploadProgress | null>(null);

  // ── Helpers ──────────────────────────────────────────────────────────────

  function addJob(job: Job) {
    setJobs((prev) => [job, ...prev]);
  }

  function updateJob(updated: Job) {
    setJobs((prev) => prev.map((j) => (j.job_id === updated.job_id ? updated : j)));
  }

  function removeJob(jobId: string) {
    setJobs((prev) => prev.filter((j) => j.job_id !== jobId));
  }

  function clearAll() {
    setJobs([]);
  }

  // ── Polling ──────────────────────────────────────────────────────────────

  async function pollUntilDone(jobId: string): Promise<Job> {
    for (let attempt = 0; attempt < MAX_POLL_ATTEMPTS; attempt++) {
      await new Promise((r) => setTimeout(r, POLL_INTERVAL_MS));
      const job = await getJobStatus(jobId);
      updateJob(job);
      if (job.status === "completed" || job.status === "failed") {
        return job;
      }
    }
    throw new Error("Job timed out after 3 minutes");
  }

  // ── Auto-download ─────────────────────────────────────────────────────────

  function triggerDownload(job: Job) {
    if (!job.download_url) return;
    const a = document.createElement("a");
    a.href = job.download_url;
    a.download = job.original_filename.replace(/\.[^.]+$/, ".webp");
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  }

  // ── Main action ───────────────────────────────────────────────────────────

  const convertFiles = useCallback(
    async (files: File[], options: ConvertWebpOptions) => {
      if (!files.length) return;
      setIsProcessing(true);
      setUploadProgress(null);

      try {
        for (const file of files) {
          const onProgress = (event: AxiosProgressEvent) => {
            if (event.total) {
              setUploadProgress({
                loaded: event.loaded,
                total: event.total,
                percentage: Math.round((event.loaded / event.total) * 100),
              });
            }
          };

          // 1. Submit conversion job
          const pendingJob = await convertToWebp(file, options, onProgress);
          addJob(pendingJob);
          setUploadProgress(null);

          // 2. Poll until done
          const doneJob = await pollUntilDone(pendingJob.job_id);

          // 3. Auto-download on success
          if (doneJob.status === "completed") {
            triggerDownload(doneJob);
          }
        }
      } finally {
        setIsProcessing(false);
        setUploadProgress(null);
      }
    },
    [],
  );

  return {
    jobs,
    isProcessing,
    uploadProgress,
    convertFiles,
    removeJob,
    clearAll,
  };
}
```

---

## Design decisions

### Why not reuse `useCompression`?

`useCompression` and `useResize` have near-identical polling and download logic.
In a production codebase this would be extracted into a shared `useJob` primitive
hook. However the existing codebase has separate hooks per feature — maintaining
that pattern avoids introducing a refactor that is outside the scope of this feature.
If desired, a `useJob` abstraction can be a follow-up task.

### Sequential file processing

`convertFiles` processes files one-by-one in a `for` loop rather than in parallel.
This matches `useCompression` / `useResize` behaviour and prevents overwhelming the
server with concurrent FFmpeg/Pillow processes.

### `MAX_POLL_ATTEMPTS` guard

Without an upper bound the polling loop would run forever if the backend gets stuck.
120 attempts × 1.5 s = 3 minutes, which is generous for even a large animated GIF.
After timeout, an error is thrown which propagates to the `finally` block, setting
`isProcessing = false` and showing a failure state in the UI.

### Auto-download filename

The downloaded file's name is derived from the original filename with the extension
replaced by `.webp`:

```typescript
job.original_filename.replace(/\.[^.]+$/, ".webp")
// "photo.jpg" → "photo.webp"
// "animation.gif" → "animation.webp"
```

### `UploadProgress` type

Reuses the existing `UploadProgress` interface from `frontend/src/types/index.ts`
(already used by `useCompression` and `useResize`). No new types needed.

---

## Dependencies

| Imported from          | Symbol              | Purpose                               |
|------------------------|---------------------|---------------------------------------|
| `react`                | `useState`, `useCallback` | React hooks                     |
| `axios`                | `AxiosProgressEvent`| Upload progress event type            |
| `@/services/api`       | `convertToWebp`     | API call from Step 6                  |
| `@/services/api`       | `getJobStatus`      | Existing poll helper                  |
| `@/types`              | `Job`, `ConvertWebpOptions`, `UploadProgress` | Types from Steps 5 |
