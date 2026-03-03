export type MediaType = "video" | "image";
export type JobStatus = "pending" | "processing" | "completed" | "failed";
export type Quality = "high" | "medium" | "low" | "tiny";
export type VideoResolution = "original" | "1080p" | "720p" | "480p" | "360p";
export type ImageMaxDimension = "original" | "1920" | "1280" | "800" | "400";

/** Resampling algorithm for image resize */
export type ResampleFilter = "lanczos" | "bilinear" | "nearest";

/** Options sent to POST /api/resize/image */
export interface ResizeImageOptions {
  width: number;
  height: number;
  maintain_aspect_ratio: boolean;
  resample: ResampleFilter;
  output_format: string | null;
}
// ── Convert to WebP ──────────────────────────────────────────────────────────

/**
 * Options sent to POST /api/convert/webp.
 * All fields map 1-to-1 to form fields accepted by the backend endpoint.
 */
export interface ConvertWebpOptions {
  /**
   * Lossy encoding quality 0–100.
   * Ignored when lossless is true.
   * Default: 80
   */
  quality: number;

  /**
   * Use lossless WebP encoding.
   * When true, the quality field is ignored.
   * Default: false
   */
  lossless: boolean;

  /**
   * Strip EXIF/XMP metadata from the output file.
   * Default: true
   */
  strip_metadata: boolean;

  /**
   * Produce animated WebP when the input is an animated GIF.
   * When false, only the first frame is converted.
   * Default: true
   */
  preserve_animation: boolean;
}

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
