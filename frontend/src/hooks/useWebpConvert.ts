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
