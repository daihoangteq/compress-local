import { useState, useEffect, useCallback } from "react";
import { checkHealth } from "@/services/api";
import type { HealthStatus } from "@/types";

interface UseHealthCheckReturn {
  isLoading: boolean;
  healthStatus: HealthStatus | null;
  error: string | null;
  ffmpegAvailable: boolean;
  retry: () => void;
}

export function useHealthCheck(): UseHealthCheckReturn {
  const [isLoading, setIsLoading] = useState(true);
  const [healthStatus, setHealthStatus] = useState<HealthStatus | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchHealth = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const status = await checkHealth();
      setHealthStatus(status);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : "Unknown error";
      setError(
        `Cannot reach the server — please make sure the backend is running. (${message})`
      );
      setHealthStatus(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchHealth();
  }, [fetchHealth]);

  const ffmpegAvailable = healthStatus?.ffmpeg ?? false;

  return { isLoading, healthStatus, error, ffmpegAvailable, retry: fetchHealth };
}
