// ...existing code...

interface FileListProps {
  files: File[];
  onRemove: (index: number) => void;
}

function formatSize(bytes: number) {
  if (bytes > 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)}MB`;
  if (bytes > 1024) return `${(bytes / 1024).toFixed(1)}KB`;
  return `${bytes}B`;
}

function getIcon(type: string) {
  if (type.startsWith("video")) return "🎬";
  if (type.startsWith("image")) return "🖼️";
  return "📄";
}

export function FileList({ files, onRemove }: FileListProps) {
  return (
    <div className="mb-4 w-full">
      {files.length === 0 ? (
        <div className="text-gray-400 text-sm">No files selected.</div>
      ) : (
        <ul className="space-y-2">
          {files.map((file, idx) => (
            <li key={file.name + file.size} className="flex items-center justify-between bg-gray-900 rounded px-3 py-2">
              <span className="flex items-center gap-2">
                <span className="text-lg">{getIcon(file.type)}</span>
                <span className="font-medium text-gray-100">{file.name}</span>
                <span className="text-xs text-gray-400">{formatSize(file.size)}</span>
              </span>
              <button
                className="text-red-400 hover:text-red-600 text-lg px-2"
                onClick={() => onRemove(idx)}
                title="Remove"
              >
                ×
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
