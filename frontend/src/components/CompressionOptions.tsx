// ...existing code...

export interface CompressVideoOptions {
  quality: "High" | "Medium" | "Low" | "Tiny";
  resolution: "Original" | "1080p" | "720p" | "480p" | "360p";
  format: "MP4";
}

export interface CompressImageOptions {
  quality: "High" | "Medium" | "Low" | "Tiny";
  maxDimension: "Original" | "1920" | "1280" | "800" | "400";
  format: "Keep original" | "JPEG" | "PNG" | "WebP";
  stripMetadata: boolean;
}

interface CompressionOptionsProps {
  mediaType: "video" | "image" | null;
  videoOptions: CompressVideoOptions;
  imageOptions: CompressImageOptions;
  onVideoOptionsChange: (opts: Partial<CompressVideoOptions>) => void;
  onImageOptionsChange: (opts: Partial<CompressImageOptions>) => void;
}

export function CompressionOptions({
  mediaType,
  videoOptions,
  imageOptions,
  onVideoOptionsChange,
  onImageOptionsChange,
}: CompressionOptionsProps) {
  return (
    <div className="bg-gray-900 rounded-lg p-4 mb-6 w-full">
      <h2 className="font-semibold mb-3 text-lg">Compression Options</h2>
      {mediaType === "video" && (
        <div className="space-y-3">
          <div>
            <label className="block mb-1">Quality:</label>
            {(["High", "Medium", "Low", "Tiny"] as const).map(q => (
              <label key={q} className="mr-4">
                <input
                  type="radio"
                  name="video-quality"
                  checked={videoOptions.quality === q}
                  onChange={() => onVideoOptionsChange({ quality: q })}
                  className="mr-1"
                />
                {q}
              </label>
            ))}
          </div>
          <div>
            <label className="block mb-1">Resolution:</label>
            <select
              value={videoOptions.resolution}
              onChange={e => onVideoOptionsChange({ resolution: e.target.value as any })}
              className="bg-gray-800 border border-gray-700 rounded px-2 py-1"
            >
              {(["Original", "1080p", "720p", "480p", "360p"] as const).map(r => (
                <option key={r} value={r}>{r}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block mb-1">Format:</label>
            <select
              value={videoOptions.format}
              onChange={e => onVideoOptionsChange({ format: e.target.value as any })}
              className="bg-gray-800 border border-gray-700 rounded px-2 py-1"
            >
              <option value="MP4">MP4</option>
            </select>
          </div>
        </div>
      )}
      {mediaType === "image" && (
        <div className="space-y-3">
          <div>
            <label className="block mb-1">Quality:</label>
            {(["High", "Medium", "Low", "Tiny"] as const).map(q => (
              <label key={q} className="mr-4">
                <input
                  type="radio"
                  name="image-quality"
                  checked={imageOptions.quality === q}
                  onChange={() => onImageOptionsChange({ quality: q })}
                  className="mr-1"
                />
                {q}
              </label>
            ))}
          </div>
          <div>
            <label className="block mb-1">Max dimension:</label>
            <select
              value={imageOptions.maxDimension}
              onChange={e => onImageOptionsChange({ maxDimension: e.target.value as any })}
              className="bg-gray-800 border border-gray-700 rounded px-2 py-1"
            >
              {(["Original", "1920", "1280", "800", "400"] as const).map(d => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="block mb-1">Format:</label>
            <select
              value={imageOptions.format}
              onChange={e => onImageOptionsChange({ format: e.target.value as any })}
              className="bg-gray-800 border border-gray-700 rounded px-2 py-1"
            >
              {(["Keep original", "JPEG", "PNG", "WebP"] as const).map(f => (
                <option key={f} value={f}>{f}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="inline-flex items-center">
              <input
                type="checkbox"
                checked={imageOptions.stripMetadata}
                onChange={e => onImageOptionsChange({ stripMetadata: e.target.checked })}
                className="mr-2"
              />
              Strip metadata
            </label>
          </div>
        </div>
      )}
      {!mediaType && <div className="text-gray-400">Select a file to see options.</div>}
    </div>
  );
}
