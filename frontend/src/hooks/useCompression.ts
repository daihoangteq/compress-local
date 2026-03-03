import { useState, useCallback, useRef } from "react";
// ...existing code...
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
  clearAll: () => Promise<void>;
}

export function useCompression(): UseCompressionReturn {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [isProcessing, setIsProcessing] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<UploadProgress>({
    loaded: 0, total: 0, percentage: 0,
  });
  const pollingRef = useRef<Map<string, ReturnType<typeof setTimeout>>>(new Map());

  // Detect media type from file
  const detectMediaType = (file: File): MediaType => {
    return file.type.startsWith("video/") ? "video" : "image";
  };

  // Trigger a browser download for a completed job
  const triggerDownload = (downloadUrl: string, filename: string) => {
    const a = document.createElement("a");
    a.href = downloadUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  // Poll a job with exponential backoff until it completes or fails
  const pollJob = useCallback((jobId: string) => {
    // Guard: don't start a second chain if one is already running for this job
    if (pollingRef.current.has(jobId)) return;

    let delay = 2000;        // start at 2 s
    const maxDelay = 10000;  // cap at 10 s

    const schedule = () => {
      const timer = window.setTimeout(async () => {
        // If the entry was removed (job removed by user), stop silently
        if (!pollingRef.current.has(jobId)) return;

        try {
          const updatedJob = await api.getJobStatus(jobId);
          setJobs(prev => prev.map(j => j.job_id === jobId ? updatedJob : j));

          if (updatedJob.status === "completed" || updatedJob.status === "failed") {
            pollingRef.current.delete(jobId);
            // Auto-download as soon as compression succeeds
            if (updatedJob.status === "completed" && updatedJob.download_url) {
              triggerDownload(updatedJob.download_url, updatedJob.original_filename);
            }
          } else {
            // Still running — back off and reschedule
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

  // Main compression function — processes files sequentially
  const compressFiles = useCallback(async (
    files: File[],
    videoOpts: CompressVideoOptions,
    imageOpts: CompressImageOptions,
  ) => {
    setIsProcessing(true);

    for (const file of files) {
      const mediaType = detectMediaType(file);
      const onProgress = (event: import("axios").AxiosProgressEvent) => {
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
    const timer = pollingRef.current.get(jobId);
    if (timer) {
      clearTimeout(timer);
      pollingRef.current.delete(jobId);
    }
  }, []);

  const clearAll = useCallback(async () => {
    // Stop all active polling
    pollingRef.current.forEach(timer => clearTimeout(timer));
    pollingRef.current.clear();
    setJobs([]);
    // Delete all files from server storage
    await api.clearStorage();
  }, []);

  return { jobs, isProcessing, uploadProgress, compressFiles, removeJob, clearAll };
}
