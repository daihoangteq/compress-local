# Step 8 — Frontend API Integration & Hooks

## Objective

Build the API client layer and custom React hooks that connect the UI components to the backend, handling file uploads with progress tracking and job status polling.

---

## Tasks

### 8.1 `src/services/api.ts` — Axios API Client

Centralized HTTP client with:
- Base URL configuration (relative `/api` in dev, configurable in prod)
- Request/response interceptors for error handling
- File upload with progress callback
- Typed response wrappers

```typescript
import axios, { AxiosProgressEvent } from "axios";
import type { Job, HealthStatus, CompressVideoOptions, CompressImageOptions } from "@/types";

const client = axios.create({
  baseURL: "/api",
  timeout: 600_000,  // 10min — large video uploads can be slow
});

// === Health ===

export async function checkHealth(): Promise<HealthStatus> {
  const { data } = await client.get<HealthStatus>("/health");
  return data;
}

// === Video Compression ===

export async function compressVideo(
  file: File,
  options: CompressVideoOptions,
  onProgress?: (event: AxiosProgressEvent) => void,
): Promise<Job> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("quality", options.quality);
  formData.append("resolution", options.resolution);
  formData.append("output_format", options.output_format);

  const { data } = await client.post<Job>("/compress/video", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: onProgress,
  });
  return data;
}

// === Image Compression ===

export async function compressImage(
  file: File,
  options: CompressImageOptions,
  onProgress?: (event: AxiosProgressEvent) => void,
): Promise<Job> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("quality", options.quality);
  formData.append("max_dimension", options.max_dimension);
  if (options.output_format) formData.append("output_format", options.output_format);
  formData.append("strip_metadata", String(options.strip_metadata));

  const { data } = await client.post<Job>("/compress/image", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: onProgress,
  });
  return data;
}

// === Job Status ===

export async function getJobStatus(jobId: string): Promise<Job> {
  const { data } = await client.get<Job>(`/status/${jobId}`);
  return data;
}

// === Download ===

export function getDownloadUrl(filename: string): string {
  return `/api/download/${filename}`;
}

// === Jobs List ===

export async function listJobs(): Promise<Job[]> {
  const { data } = await client.get<{ jobs: Job[]; total: number }>("/jobs");
  return data.jobs;
}

export async function deleteJob(jobId: string): Promise<void> {
  await client.delete(`/jobs/${jobId}`);
}
```

**Key decisions:**
- **10-minute timeout**: Large video files on slow local disks can take minutes to upload
- **`FormData` for uploads**: Standard browser multipart encoding; Axios handles boundary automatically
- **`onUploadProgress`**: Axios wraps XMLHttpRequest progress events; works for upload phase only
- **Relative `/api` base URL**: Works with both Vite proxy (dev) and reverse proxy (prod)

### 8.2 `src/hooks/useUpload.ts` — File Upload Hook

Manages the upload lifecycle for a single file:

```typescript
import { useState, useCallback } from "react";
import type { UploadProgress } from "@/types";

interface UseUploadReturn {
  progress: UploadProgress;
  isUploading: boolean;
  error: string | null;
  upload: (uploadFn: () => Promise<void>) => Promise<void>;
  reset: () => void;
}

export function useUpload(): UseUploadReturn {
  const [progress, setProgress] = useState<UploadProgress>({
    loaded: 0, total: 0, percentage: 0,
  });
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const upload = useCallback(async (uploadFn: () => Promise<void>) => {
    setIsUploading(true);
    setError(null);
    try {
      await uploadFn();
    } catch (err: any) {
      const message = err.response?.data?.detail || err.message || "Upload failed";
      setError(message);
      throw err;
    } finally {
      setIsUploading(false);
    }
  }, []);

  const reset = useCallback(() => {
    setProgress({ loaded: 0, total: 0, percentage: 0 });
    setIsUploading(false);
    setError(null);
  }, []);

  return { progress, isUploading, error, upload, reset };
}
```

### 8.3 `src/hooks/useCompression.ts` — Compression Orchestrator Hook

The main hook that ties everything together:

```typescript
import { useState, useCallback, useRef } from "react";
import * as api from "@/services/api";
import type {
  Job, MediaType, CompressVideoOptions, CompressImageOptions, UploadProgress
} from "@/types";

interface UseCompressionReturn {
  jobs: Job[];
  isProcessing: boolean;
  uploadProgress: UploadProgress;
  compressFiles: (
    files: File[],
    videoOpts: CompressVideoOptions,
    imageOpts: CompressImageOptions,
  ) => Promise<void>;
  removeJob: (jobId: string) => void;
  clearAll: () => void;
}

export function useCompression(): UseCompressionReturn {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<UploadProgress>({
    loaded: 0, total: 0, percentage: 0,
  });
  const pollingRef = useRef<Map<string, NodeJS.Timeout>>(new Map());

  // Detect media type from file
  const detectMediaType = (file: File): MediaType => {
    return file.type.startsWith("video/") ? "video" : "image";
  };

  // Poll a job until it completes or fails
  const pollJob = useCallback((jobId: string) => {
    const interval = setInterval(async () => {
      try {
        const updatedJob = await api.getJobStatus(jobId);
        setJobs(prev => prev.map(j => j.job_id === jobId ? updatedJob : j));
        if (updatedJob.status === "completed" || updatedJob.status === "failed") {
          clearInterval(interval);
          pollingRef.current.delete(jobId);
        }
      } catch {
        clearInterval(interval);
        pollingRef.current.delete(jobId);
      }
    }, 1000);  // Poll every 1 second
    pollingRef.current.set(jobId, interval);
  }, []);

  // Main compression function — processes files sequentially
  const compressFiles = useCallback(async (
    files: File[],
    videoOpts: CompressVideoOptions,
    imageOpts: CompressImageOptions,
  ) => {
    setIsProcessing(true);

    for (const file of files) {
      const mediaType = detectMediaType(file);
      const onProgress = (event: any) => {
        setUploadProgress({
          loaded: event.loaded ?? 0,
          total: event.total ?? 0,
          percentage: event.total ? Math.round((event.loaded / event.total) * 100) : 0,
        });
      };

      try {
        let job: Job;
        if (mediaType === "video") {
          job = await api.compressVideo(file, videoOpts, onProgress);
        } else {
          job = await api.compressImage(file, imageOpts, onProgress);
        }
        setJobs(prev => [job, ...prev]);
        pollJob(job.job_id);
      } catch (err: any) {
        // Add a failed "pseudo-job" so user sees the error
        const failedJob: Job = {
          job_id: `error-${Date.now()}`,
          status: "failed",
          media_type: mediaType,
          original_filename: file.name,
          original_size: file.size,
          compressed_size: null,
          compression_ratio: null,
          download_url: null,
          error: err.response?.data?.detail || err.message,
        };
        setJobs(prev => [failedJob, ...prev]);
      }
    }

    setIsProcessing(false);
    setUploadProgress({ loaded: 0, total: 0, percentage: 0 });
  }, [pollJob]);

  const removeJob = useCallback((jobId: string) => {
    setJobs(prev => prev.filter(j => j.job_id !== jobId));
    // Stop polling if still active
    const interval = pollingRef.current.get(jobId);
    if (interval) {
      clearInterval(interval);
      pollingRef.current.delete(jobId);
    }
  }, []);

  const clearAll = useCallback(() => {
    // Stop all active polling
    pollingRef.current.forEach(interval => clearInterval(interval));
    pollingRef.current.clear();
    setJobs([]);
  }, []);

  return { jobs, isProcessing, uploadProgress, compressFiles, removeJob, clearAll };
}
```

**Key decisions:**
- **Sequential file processing**: Upload files one by one to avoid overwhelming the server and to show per-file progress
- **Polling interval of 1s**: Good balance between responsiveness and network overhead for local use
- **Pseudo-jobs for errors**: Failed uploads still appear in the job list so users see what went wrong
- **Cleanup on unmount**: Polling intervals are tracked in a ref and cleared when jobs complete

### 8.4 Wire Hooks into `App.tsx`

```tsx
function App() {
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [videoOptions, setVideoOptions] = useState<CompressVideoOptions>({
    quality: "medium", resolution: "original", output_format: "mp4",
  });
  const [imageOptions, setImageOptions] = useState<CompressImageOptions>({
    quality: "medium", max_dimension: "original", output_format: null, strip_metadata: true,
  });

  const { jobs, isProcessing, uploadProgress, compressFiles, removeJob, clearAll } = useCompression();

  const handleCompress = async () => {
    if (selectedFiles.length === 0) return;
    await compressFiles(selectedFiles, videoOptions, imageOptions);
    setSelectedFiles([]);
  };

  // ... render components with these props
}
```

---

## Data Flow Diagram

```
User drops file
  → UploadZone.onFilesSelected → App.setSelectedFiles
  → User picks options → CompressionOptions → App.setVideoOptions / setImageOptions
  → User clicks "Compress"
    → App.handleCompress()
      → useCompression.compressFiles()
        → api.compressVideo/Image() (uploads file, gets job_id)
          → Axios onUploadProgress → uploadProgress state → ProgressBar
        → pollJob(job_id) starts
          → api.getJobStatus() every 1s → updates jobs[] → ResultCard
        → When status="completed" → polling stops → download URL available
```

---

## Acceptance Criteria

- [ ] File upload shows real-time progress percentage
- [ ] After upload, job transitions: pending → processing → completed (visible in UI)
- [ ] Download works: clicking download button saves compressed file locally
- [ ] Multiple files can be queued and processed sequentially
- [ ] Network errors show user-friendly error messages
- [ ] Polling stops when job completes or fails
- [ ] No memory leaks: intervals cleaned up on component unmount

---

## Files Created / Modified

| File                                    | Action | Purpose                                         |
| --------------------------------------- | ------ | ----------------------------------------------- |
| `frontend/src/services/api.ts`          | CREATE | Axios API client with typed endpoints            |
| `frontend/src/hooks/useUpload.ts`       | CREATE | Upload progress tracking hook                    |
| `frontend/src/hooks/useCompression.ts`  | CREATE | Main compression orchestrator hook               |
| `frontend/src/App.tsx`                  | MODIFY | Wire hooks and state into component tree         |
