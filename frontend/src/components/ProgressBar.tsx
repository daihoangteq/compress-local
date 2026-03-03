// ...existing code...

interface ProgressBarProps {
  phase: "idle" | "uploading" | "processing" | "completed" | "failed";
  uploadProgress: number; // 0-100
  filename: string;
}

const phaseLabel: Record<ProgressBarProps["phase"], string> = {
  idle: "Idle",
  uploading: "Uploading",
  processing: "Processing",
  completed: "Completed",
  failed: "Failed",
};

export function ProgressBar({ phase, uploadProgress, filename }: ProgressBarProps) {
  return (
    <div className="w-full mb-4">
      <div className="flex justify-between items-center mb-1">
        <span className="text-sm text-gray-300">{filename}</span>
        <span className="text-xs text-gray-400">{phaseLabel[phase]}</span>
      </div>
      <div className="relative h-4 bg-gray-800 rounded overflow-hidden">
        <div
          className={`absolute left-0 top-0 h-full transition-all duration-300 ${phase === "failed" ? "bg-red-500" : "bg-gradient-to-r from-blue-500 via-purple-500 to-pink-500"}`}
          style={{ width: `${uploadProgress}%` }}
        />
        <span className="absolute right-2 top-0 text-xs text-gray-200 h-full flex items-center">
          {phase === "processing" ? (
            <span className="animate-spin mr-1">⏳</span>
          ) : null}
          {phase === "completed" ? "100%" : `${Math.round(uploadProgress)}%`}
        </span>
      </div>
    </div>
  );
}
