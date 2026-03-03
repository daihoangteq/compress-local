# Step 8 — Frontend Hook: `useResize.ts`

## Goal

Create a React hook `useResize` that manages the resize submission flow:
uploading the file, creating a job, polling for completion, and triggering
download — mirroring the existing `useCompression` hook pattern.

---

## File to create

**`frontend/src/hooks/useResize.ts`**

---

## Hook API

```typescript
interface UseResizeReturn {
  jobs: Job[];
  isProcessing: boolean;
  uploadProgress: UploadProgress;
  resizeFile: (file: File, options: ResizeImageOptions) => Promise<void>;
  removeJob: (jobId: string) => void;
}
```

---

## Full implementation

```typescript
import { useState, useCallback, useRef } from "react";
import * as api from "@/services/api";
import type { Job, ResizeImageOptions, UploadProgress } from "@/types";

interface UseResizeReturn {
  jobs: Job[];
  isProcessing: boolean;
  uploadProgress: UploadProgress;
  resizeFile: (file: File, options: ResizeImageOptions) => Promise<void>;
  removeJob: (jobId: string) => void;
}

export function useResize(): UseResizeReturn {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<UploadProgress>({
    loaded: 0,
    total: 0,
    percentage: 0,
  });
  const pollingRef = useRef<Map<string, ReturnType<typeof setTimeout>>>(new Map());

  const triggerDownload = (downloadUrl: string, filename: string) => {
    const a = document.createElement("a");
    a.href = downloadUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  const pollJob = useCallback((jobId: string) => {
    if (pollingRef.current.has(jobId)) return;

    let delay = 1500;
    const maxDelay = 8000;

    const schedule = () => {
      const timer = window.setTimeout(async () => {
        if (!pollingRef.current.has(jobId)) return;

        try {
          const updated = await api.getJobStatus(jobId);
          setJobs(prev => prev.map(j => (j.job_id === jobId ? updated : j)));

          if (updated.status === "completed" || updated.status === "failed") {
            pollingRef.current.delete(jobId);
            if (updated.status === "completed" && updated.download_url) {
              triggerDownload(updated.download_url, updated.original_filename);
            }
          } else {
            delay = Math.min(delay * 1.5, maxDelay);
            pollingRef.current.set(jobId, schedule());
          }
        } catch {
          pollingRef.current.delete(jobId);
        }
      }, delay);
      return timer;
    };

    pollingRef.current.set(jobId, schedule());
  }, []);

  const resizeFile = useCallback(
    async (file: File, options: ResizeImageOptions) => {
      setIsProcessing(true);
      const onProgress = (event: import("axios").AxiosProgressEvent) => {
        setUploadProgress({
          loaded: event.loaded ?? 0,
          total: event.total ?? 0,
          percentage: event.total
            ? Math.round((event.loaded / event.total) * 100)
            : 0,
        });
      };

      try {
        const job = await api.resizeImage(file, options, onProgress);
        setJobs(prev => [job, ...prev]);
        pollJob(job.job_id);
      } catch (err: any) {
        const failedJob: Job = {
          job_id: `error-${Date.now()}`,
          status: "failed",
          media_type: "image",
          original_filename: file.name,
          original_size: file.size,
          compressed_size: null,
          compression_ratio: null,
          download_url: null,
          error: err.response?.data?.detail || err.message,
        };
        setJobs(prev => [failedJob, ...prev]);
      }

      setIsProcessing(false);
      setUploadProgress({ loaded: 0, total: 0, percentage: 0 });
    },
    [pollJob],
  );

  const removeJob = useCallback((jobId: string) => {
    setJobs(prev => prev.filter(j => j.job_id !== jobId));
    const timer = pollingRef.current.get(jobId);
    if (timer) {
      clearTimeout(timer);
      pollingRef.current.delete(jobId);
    }
  }, []);

  return { jobs, isProcessing, uploadProgress, resizeFile, removeJob };
}
```

---

## Differences from `useCompression`

| Aspect              | `useCompression`               | `useResize`                      |
|---------------------|-------------------------------|----------------------------------|
| Processes multiple  | Yes (loop over files)          | Single file at a time            |
| Options per call    | videoOpts + imageOpts          | Single `ResizeImageOptions`      |
| Polling start delay | 2 000 ms                       | 1 500 ms (resize is faster)      |
| `clearAll` method   | Yes (shared storage)           | No — uses compression's clearAll |

The hook intentionally handles **one file** per `resizeFile()` call because
resize operations are quick and the UI naturally works with a single image.
Batch support can be added later by looping in `App.tsx`.
