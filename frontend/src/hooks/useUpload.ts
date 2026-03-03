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
