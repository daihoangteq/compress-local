import axios from "axios";
import type { AxiosProgressEvent } from "axios";
import type {
  Job, HealthStatus,
  CompressVideoOptions, CompressImageOptions,
  ResizeImageOptions,
  ConvertWebpOptions,
} from "@/types";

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

// === Convert to WebP ===

/**
 * Convert an image to WebP format.
 *
 * Sends a multipart/form-data POST to /api/convert/webp.
 * Returns a Job in PENDING state; poll /api/status/{job_id} for completion.
 *
 * @param file       - The source image File object
 * @param options    - Conversion settings (quality, lossless, metadata, animation)
 * @param onProgress - Optional upload progress callback
 */
export async function convertToWebp(
  file: File,
  options: ConvertWebpOptions,
  onProgress?: (event: AxiosProgressEvent) => void,
): Promise<Job> {
  const formData = new FormData();
  formData.append("file",                file);
  formData.append("quality",             String(options.quality));
  formData.append("lossless",            String(options.lossless));
  formData.append("strip_metadata",      String(options.strip_metadata));
  formData.append("preserve_animation",  String(options.preserve_animation));

  const { data } = await client.post<Job>("/convert/webp", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: onProgress,
  });
  return data;
}
// === Job Status ===

export async function getJobStatus(jobId: string): Promise<Job> {
  const { data } = await client.get<Job>(`/compress/status/${jobId}`);
  return data;
}

// === Download ===

export function getDownloadUrl(filename: string): string {
  return `/api/compress/download/${filename}`;
}

// === Jobs List ===

export async function listJobs(): Promise<Job[]> {
  const { data } = await client.get<{ jobs: Job[]; total: number }>("/jobs");
  return data.jobs;
}

export async function deleteJob(jobId: string): Promise<void> {
  await client.delete(`/jobs/${jobId}`);
}

export async function clearStorage(): Promise<{ deleted_files: number; message: string }> {
  const { data } = await client.delete<{ deleted_files: number; message: string }>("/compress/clear");
  return data;
}
