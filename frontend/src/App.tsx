import { useState } from "react";
import { WebpOptions } from "./components/WebpOptions";
import type { WebpFormOptions } from "./components/WebpOptions";
import { useWebpConvert } from "./hooks/useWebpConvert";
import type { ConvertWebpOptions } from "./types";
import { useHealthCheck } from "./hooks/useHealthCheck";
import { LoadingScreen } from "./components/LoadingScreen";
import { StatusAlert } from "./components/StatusAlert";
import { Layout } from "./components/Layout";
import { UploadZone } from "./components/UploadZone";
import type {
  CompressVideoOptions as UIVideoOptions,
  CompressImageOptions as UIImageOptions,
} from "./components/CompressionOptions";
import { ResizeOptions } from "./components/ResizeOptions";
import type { ResizeFormOptions } from "./components/ResizeOptions";
import { FileList } from "./components/FileList";
import { ProgressBar } from "./components/ProgressBar";
import { ResultCard } from "./components/ResultCard";
import { useCompression } from "./hooks/useCompression";
import { useResize } from "./hooks/useResize";
import type { CompressVideoOptions, CompressImageOptions } from "./types";
import { CompressionOptions } from "./components/CompressionOptions";

function getMediaType(files: File[]): "video" | "image" | null {
  if (!files.length) return null;
  const type = files[0].type;
  if (type.startsWith("video")) return "video";
  if (type.startsWith("image")) return "image";
  return null;
}

// Map UI option strings (capitalized) → API option strings (lowercase)
function toApiVideoOpts(ui: UIVideoOptions): CompressVideoOptions {
  return {
    quality: ui.quality.toLowerCase() as CompressVideoOptions["quality"],
    resolution:
      ui.resolution.toLowerCase() as CompressVideoOptions["resolution"],
    output_format: ui.format.toLowerCase(),
  };
}

function toApiImageOpts(ui: UIImageOptions): CompressImageOptions {
  const formatMap: Record<UIImageOptions["format"], string | null> = {
    "Keep original": null,
    JPEG: "jpeg",
    PNG: "png",
    WebP: "webp",
  };
  return {
    quality: ui.quality.toLowerCase() as CompressImageOptions["quality"],
    max_dimension:
      ui.maxDimension.toLowerCase() as CompressImageOptions["max_dimension"],
    output_format: formatMap[ui.format],
    strip_metadata: ui.stripMetadata,
  };
}

type AppMode = "compress" | "resize" | "webp";

function readImageDimensions(
  file: File,
): Promise<{ width: number; height: number }> {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new window.Image();
    img.onload = () => {
      resolve({ width: img.naturalWidth, height: img.naturalHeight });
      URL.revokeObjectURL(url);
    };
    img.onerror = reject;
    img.src = url;
  });
}

function App() {
  const {
    isLoading: healthLoading,
    error: healthError,
    ffmpegAvailable,
    retry: retryHealth,
  } = useHealthCheck();
  const [ffmpegAlertDismissed, setFfmpegAlertDismissed] = useState(false);

  const [mode, setMode] = useState<AppMode>("compress");
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [clearing, setClearing] = useState(false);
  const [videoOptions, setVideoOptions] = useState<UIVideoOptions>({
    quality: "Medium",
    resolution: "Original",
    format: "MP4",
  });
  const [imageOptions, setImageOptions] = useState<UIImageOptions>({
    quality: "Medium",
    maxDimension: "Original",
    format: "Keep original",
    stripMetadata: true,
  });
  const [resizeOptions, setResizeOptions] = useState<ResizeFormOptions>({
    width: 800,
    height: 600,
    maintainAspectRatio: false,
    resample: "Lanczos",
    format: "Keep original",
  });
  const [imageDimensions, setImageDimensions] = useState({
    width: 0,
    height: 0,
  });
  const [webpOptions, setWebpOptions] = useState<WebpFormOptions>({
    quality: 80,
    lossless: false,
    stripMetadata: true,
    preserveAnimation: true,
  });
  const webp = useWebpConvert();

  const {
    jobs,
    isProcessing,
    uploadProgress,
    compressFiles,
    removeJob,
    clearAll,
  } = useCompression();
  const resize = useResize();

  function handleFiles(files: File[]) {
    setSelectedFiles(files);
    if (files.length && files[0].type.startsWith("image/")) {
      readImageDimensions(files[0]).then((dims) => {
        setImageDimensions(dims);
        setResizeOptions((prev) => ({
          ...prev,
          width: dims.width,
          height: dims.height,
        }));
      });
    } else {
      setImageDimensions({ width: 0, height: 0 });
    }
  }

  function handleRemove(idx: number) {
    setSelectedFiles((files) => files.filter((_, i) => i !== idx));
  }

  async function handleCompress() {
    if (!selectedFiles.length) return;
    await compressFiles(
      selectedFiles,
      toApiVideoOpts(videoOptions),
      toApiImageOpts(imageOptions),
    );
    setSelectedFiles([]);
  }

  async function handleResize() {
    if (!selectedFiles.length) return;
    const file = selectedFiles[0];
    const formatMap: Record<string, string | null> = {
      "Keep original": null,
      JPEG: "jpeg",
      PNG: "png",
      WebP: "webp",
    };
    await resize.resizeFile(file, {
      width: resizeOptions.width,
      height: resizeOptions.height,
      maintain_aspect_ratio: resizeOptions.maintainAspectRatio,
      resample:
        resizeOptions.resample.toLowerCase() as import("@/types").ResampleFilter,
      output_format: formatMap[resizeOptions.format],
    });
    setSelectedFiles([]);
  }

  async function handleClearStorage() {
    if (
      !window.confirm(
        "Delete all files in uploads & outputs? This cannot be undone.",
      )
    )
      return;
    setClearing(true);
    try {
      await clearAll();
    } finally {
      setClearing(false);
    }
  }

  const mediaType = getMediaType(selectedFiles);
  const isGif =
    selectedFiles.length > 0 && selectedFiles[0].type === "image/gif";

  function toApiWebpOpts(ui: WebpFormOptions): ConvertWebpOptions {
    return {
      quality: ui.quality,
      lossless: ui.lossless,
      strip_metadata: ui.stripMetadata,
      preserve_animation: ui.preserveAnimation,
    };
  }

  // --- Loading gate ---
  if (healthLoading) {
    return <LoadingScreen />;
  }

  const healthIndicator = healthError
    ? "error"
    : ffmpegAvailable
      ? "healthy"
      : "degraded";

  return (
    <Layout healthIndicator={healthIndicator}>
      {/* Backend unreachable error */}
      {healthError && (
        <StatusAlert
          severity="error"
          message={healthError}
          onRetry={retryHealth}
        />
      )}

      {/* FFmpeg missing warning (dismissible) */}
      {!healthError && !ffmpegAvailable && !ffmpegAlertDismissed && (
        <StatusAlert
          severity="warning"
          message="FFmpeg is not installed on the server. Video compression and conversion features will not work."
          onDismiss={() => setFfmpegAlertDismissed(true)}
        />
      )}
      <div className="flex gap-2 mb-4">
        <button
          className={`px-4 py-2 rounded font-semibold ${
            mode === "compress"
              ? "bg-blue-600 text-white"
              : "bg-gray-700 text-gray-300"
          }`}
          onClick={() => setMode("compress")}
        >
          Compress
        </button>
        <button
          className={`px-4 py-2 rounded font-semibold ${
            mode === "resize"
              ? "bg-blue-600 text-white"
              : "bg-gray-700 text-gray-300"
          }`}
          onClick={() => setMode("resize")}
        >
          Resize
        </button>
        <button
          className={`px-4 py-2 rounded font-semibold ${
            mode === "webp"
              ? "bg-blue-600 text-white"
              : "bg-gray-700 text-gray-300"
          }`}
          onClick={() => setMode("webp")}
        >
          Convert to WebP
        </button>
      </div>
      <UploadZone onFilesSelected={handleFiles} />
      <FileList files={selectedFiles} onRemove={handleRemove} />
      {mode === "compress" && (
        <>
          <CompressionOptions
            mediaType={mediaType}
            videoOptions={videoOptions}
            imageOptions={imageOptions}
            onVideoOptionsChange={(opts: Partial<UIVideoOptions>) =>
              setVideoOptions((v) => ({ ...v, ...opts }))
            }
            onImageOptionsChange={(opts: Partial<UIImageOptions>) =>
              setImageOptions((v) => ({ ...v, ...opts }))
            }
          />
          <button
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded font-semibold mb-6 disabled:opacity-50"
            onClick={handleCompress}
            disabled={
              !selectedFiles.length ||
              isProcessing ||
              resize.isProcessing ||
              webp.isProcessing
            }
          >
            {isProcessing ? "Compressing…" : "Compress"}
          </button>
        </>
      )}
      {mode === "resize" && mediaType === "image" && (
        <>
          <ResizeOptions
            originalWidth={imageDimensions.width}
            originalHeight={imageDimensions.height}
            options={resizeOptions}
            onChange={(opts) =>
              setResizeOptions((prev) => ({ ...prev, ...opts }))
            }
          />
          <button
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded font-semibold mb-6 disabled:opacity-50"
            onClick={handleResize}
            disabled={
              !selectedFiles.length ||
              isProcessing ||
              resize.isProcessing ||
              webp.isProcessing
            }
          >
            {resize.isProcessing ? "Resizing…" : "Resize"}
          </button>
        </>
      )}
      {mode === "resize" && mediaType === "video" && (
        <p className="text-yellow-400 mb-4">
          Resize is only available for images. Switch to Compress for videos.
        </p>
      )}
      {mode === "webp" && mediaType === "image" && (
        <>
          <WebpOptions
            options={webpOptions}
            onChange={setWebpOptions}
            isProcessing={webp.isProcessing}
            isGif={isGif}
          />
          <button
            type="button"
            onClick={() =>
              webp.convertFiles(selectedFiles, toApiWebpOpts(webpOptions))
            }
            disabled={isProcessing}
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded font-semibold mb-6 disabled:opacity-50"
            aria-busy={isProcessing}
          >
            {isProcessing ? "Converting…" : "Convert to WebP"}
          </button>
        </>
      )}
      {mode === "webp" && mediaType === "video" && (
        <p className="hint-warning">
          WebP conversion is for images only. Switch to Compress to process
          videos.
        </p>
      )}
      <button
        className="ml-3 mb-6 bg-red-700 hover:bg-red-800 text-white px-4 py-2 rounded font-semibold disabled:opacity-50"
        onClick={handleClearStorage}
        disabled={
          isProcessing || clearing || resize.isProcessing || webp.isProcessing
        }
        title="Delete all files from uploads and outputs folders on the server"
      >
        {clearing ? "Clearing…" : "Clear Storage"}
      </button>
      {(isProcessing || resize.isProcessing || webp.isProcessing) && (
        <ProgressBar
          phase="uploading"
          uploadProgress={
            mode === "compress"
              ? uploadProgress.percentage
              : mode === "resize"
              ? resize.uploadProgress.percentage
              : webp.uploadProgress
              ? webp.uploadProgress.percentage
              : 0
          }
          filename={selectedFiles[0]?.name ?? ""}
        />
      )}
      {[...jobs, ...resize.jobs, ...webp.jobs].map((job) => (
        <ResultCard
          key={job.job_id}
          job={job}
          onRemove={() => {
            if (jobs.find((j) => j.job_id === job.job_id))
              removeJob(job.job_id);
            else if (resize.jobs.find((j) => j.job_id === job.job_id))
              resize.removeJob(job.job_id);
            else webp.removeJob(job.job_id);
          }}
        />
      ))}
    </Layout>
  );
}

export default App;
