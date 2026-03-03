import type { Job } from "@/types";

interface ResultCardProps {
  job: Job;
  onRemove?: () => void;
}

function formatSize(bytes: number) {
  if (bytes > 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)}MB`;
  if (bytes > 1024) return `${(bytes / 1024).toFixed(1)}KB`;
  return `${bytes}B`;
}

export function ResultCard({ job, onRemove }: ResultCardProps) {
  const isPending = job.status === "pending" || job.status === "processing";
  const isCompleted = job.status === "completed";
  const isFailed = job.status === "failed";

  const savings = isCompleted && job.original_size && job.compressed_size
    ? 100 * (1 - job.compressed_size / job.original_size)
    : 0;
  const ratio = isCompleted && job.original_size && job.compressed_size
    ? job.compressed_size / job.original_size
    : 0;

  return (
    <div className={`rounded-lg p-4 mb-4 flex flex-col gap-2 shadow border ${
      isPending  ? "bg-gray-900 border-blue-800" :
      isCompleted ? "bg-gray-900 border-green-800" :
                    "bg-gray-900 border-red-800"
    }`}>
      {/* Header row */}
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          {/* Status icon */}
          {isPending && (
            <span className="shrink-0 w-4 h-4 rounded-full border-2 border-blue-500 border-t-transparent animate-spin" />
          )}
          {isCompleted && (
            <span className="shrink-0 text-green-400 text-base leading-none">✓</span>
          )}
          {isFailed && (
            <span className="shrink-0 text-red-400 text-base leading-none">✕</span>
          )}
          <span className="font-medium text-gray-100 truncate text-sm">{job.original_filename}</span>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          {/* Status badge */}
          {isPending && (
            <span className="text-xs text-blue-400 bg-blue-900/40 px-2 py-0.5 rounded-full">
              {job.status === "pending" ? "Pending…" : "Compressing…"}
            </span>
          )}
          {isCompleted && job.download_url && (
            <a
              href={job.download_url}
              download={job.original_filename}
              className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-1 rounded text-sm"
            >
              Re-download
            </a>
          )}
          {onRemove && (
            <button className="text-gray-500 hover:text-red-400 text-lg px-1" onClick={onRemove} title="Remove">×</button>
          )}
        </div>
      </div>

      {/* Pending: indeterminate progress bar */}
      {isPending && (
        <div className="w-full h-1.5 bg-gray-800 rounded overflow-hidden">
          <div className="h-full w-1/3 bg-blue-500 rounded animate-[slide_1.4s_ease-in-out_infinite]"
            style={{ animation: "slide 1.4s ease-in-out infinite" }} />
        </div>
      )}

      {/* Completed: size comparison + savings bar */}
      {isCompleted && (
        <>
          <div className="flex items-center gap-3">
            <span className="text-xs text-gray-400">
              {formatSize(job.original_size)} → {job.compressed_size != null ? formatSize(job.compressed_size) : "—"}
            </span>
            <span className="text-xs font-medium text-green-400">−{savings.toFixed(1)}% saved</span>
          </div>
          <div className="w-full h-2 bg-gray-800 rounded overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-green-500 to-blue-500 transition-all duration-500"
              style={{ width: `${100 * (1 - ratio)}%` }}
            />
          </div>
        </>
      )}

      {/* Failed: error message */}
      {isFailed && (
        <div className="text-red-400 text-sm">
          {job.error || "Compression failed."}
        </div>
      )}
    </div>
  );
}

// Inject indeterminate slide keyframe (once)
const style = document.createElement("style");
style.textContent = `@keyframes slide { 0%{transform:translateX(-100%)} 100%{transform:translateX(400%)} }`;
document.head.appendChild(style);
