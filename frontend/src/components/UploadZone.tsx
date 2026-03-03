import { useRef, useState } from "react";

interface UploadZoneProps {
  onFilesSelected: (files: File[]) => void;
  maxSizeMB?: number;
  disabled?: boolean;
}

// ...existing code...
const ACCEPTED_EXTS = ["mp4", "mov", "jpg", "jpeg", "png", "webp"];

export function UploadZone({ onFilesSelected, maxSizeMB = 200, disabled }: UploadZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function handleFiles(files: FileList | File[]) {
    const valid: File[] = [];
    for (const file of Array.from(files)) {
      const ext = file.name.split(".").pop()?.toLowerCase();
      if (!ext || !ACCEPTED_EXTS.includes(ext)) {
        setError(`Unsupported file type: ${file.name}`);
        continue;
      }
      if (file.size > maxSizeMB * 1024 * 1024) {
        setError(`File too large: ${file.name}`);
        continue;
      }
      valid.push(file);
    }
    if (valid.length) {
      setError(null);
      onFilesSelected(valid);
    }
  }

  return (
    <div
      className={`border-2 rounded-lg p-6 mb-6 flex flex-col items-center justify-center transition-colors cursor-pointer select-none w-full bg-gray-900/60 ${dragOver ? "border-blue-400 bg-gray-800" : "border-gray-700"} ${disabled ? "opacity-50 pointer-events-none" : ""}`}
      onClick={() => !disabled && inputRef.current?.click()}
      onDragOver={e => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={e => {
        e.preventDefault();
        setDragOver(false);
        if (!disabled) handleFiles(e.dataTransfer.files);
      }}
      aria-disabled={disabled}
    >
      <input
        ref={inputRef}
        type="file"
        multiple
        accept="video/*,image/*"
        className="hidden"
        disabled={disabled}
        onChange={e => {
          if (e.target.files) handleFiles(e.target.files);
        }}
      />
      <div className="flex flex-col items-center gap-2">
        <span className="text-lg font-medium">Drop files here or click to upload video / image</span>
        <span className="text-xs text-gray-400">Supported: mp4, mov, jpg, png, webp</span>
      </div>
      {error && <div className="mt-2 text-red-400 text-sm">{error}</div>}
    </div>
  );
}
