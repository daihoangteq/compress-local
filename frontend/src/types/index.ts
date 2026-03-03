export type MediaType = "video" | "image";
export type JobStatus = "pending" | "processing" | "completed" | "failed";
export type Quality = "high" | "medium" | "low" | "tiny";
export type VideoResolution = "original" | "1080p" | "720p" | "480p" | "360p";
export type ImageMaxDimension = "original" | "1920" | "1280" | "800" | "400";

export interface Job {
  job_id: string;
  status: JobStatus;
  media_type: MediaType;
  original_filename: string;
  original_size: number;
  compressed_size: number | null;
  compression_ratio: number | null;
  download_url: string | null;
  error: string | null;
}

export interface CompressVideoOptions {
  quality: Quality;
  resolution: VideoResolution;
  output_format: string;
}

export interface CompressImageOptions {
  quality: Quality;
  max_dimension: ImageMaxDimension;
  output_format: string | null;
  strip_metadata: boolean;
}

export interface UploadProgress {
  loaded: number;
  total: number;
  percentage: number;
}

export interface HealthStatus {
  status: string;
  ffmpeg: boolean;
}
