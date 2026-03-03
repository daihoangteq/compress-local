import { useCallback } from "react";

export interface ResizeFormOptions {
  width: number;
  height: number;
  maintainAspectRatio: boolean;
  resample: "Lanczos" | "Bilinear" | "Nearest";
  format: "Keep original" | "JPEG" | "PNG" | "WebP";
}

export interface ResizeOptionsProps {
  originalWidth: number;
  originalHeight: number;
  options: ResizeFormOptions;
  onChange: (opts: Partial<ResizeFormOptions>) => void;
}

export function ResizeOptions({
  originalWidth,
  originalHeight,
  options,
  onChange,
}: ResizeOptionsProps) {
  const aspectRatio =
    originalWidth && originalHeight ? originalWidth / originalHeight : 1;

  const handleWidthChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const w = Math.max(1, Math.min(10000, Number(e.target.value) || 1));
      if (options.maintainAspectRatio) {
        onChange({ width: w, height: Math.round(w / aspectRatio) });
      } else {
        onChange({ width: w });
      }
    },
    [aspectRatio, options.maintainAspectRatio, onChange],
  );

  const handleHeightChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const h = Math.max(1, Math.min(10000, Number(e.target.value) || 1));
      if (options.maintainAspectRatio) {
        onChange({ height: h, width: Math.round(h * aspectRatio) });
      } else {
        onChange({ height: h });
      }
    },
    [aspectRatio, options.maintainAspectRatio, onChange],
  );

  const handleToggleAspectRatio = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const checked = e.target.checked;
      if (checked) {
        // Snap height to match current width
        onChange({
          maintainAspectRatio: true,
          height: Math.round(options.width / aspectRatio),
        });
      } else {
        onChange({ maintainAspectRatio: false });
      }
    },
    [aspectRatio, options.width, onChange],
  );

  return (
    <div className="bg-gray-900 rounded-lg p-4 mb-6 w-full">
      <h2 className="font-semibold mb-3 text-lg">Resize Options</h2>

      {originalWidth > 0 && (
        <p className="text-gray-400 text-sm mb-3">
          Current size: {originalWidth} × {originalHeight}
        </p>
      )}

      {/* Dimensions */}
      <div className="flex items-center gap-2 mb-3">
        <label className="w-16">Width:</label>
        <input
          type="number"
          min={1}
          max={10000}
          value={options.width}
          onChange={handleWidthChange}
          className="bg-gray-800 border border-gray-700 rounded px-2 py-1 w-24"
        />
        <span className="text-gray-400">×</span>
        <label className="w-16">Height:</label>
        <input
          type="number"
          min={1}
          max={10000}
          value={options.height}
          onChange={handleHeightChange}
          className="bg-gray-800 border border-gray-700 rounded px-2 py-1 w-24"
        />
        <span className="text-gray-500 text-sm">px</span>
      </div>

      {/* Aspect ratio lock */}
      <div className="mb-3">
        <label className="inline-flex items-center cursor-pointer">
          <input
            type="checkbox"
            checked={options.maintainAspectRatio}
            onChange={handleToggleAspectRatio}
            className="mr-2"
          />
          Maintain aspect ratio
        </label>
      </div>

      {/* Resample */}
      <div className="mb-3">
        <label className="block mb-1">Resample:</label>
        <select
            value={options.resample}
            onChange={e =>
              onChange({ resample: e.target.value as ResizeFormOptions["resample"] })
            }
          className="bg-gray-800 border border-gray-700 rounded px-2 py-1"
        >
          {(["Lanczos", "Bilinear", "Nearest"] as const).map(r => (
            <option key={r} value={r}>{r}</option>
          ))}
        </select>
      </div>

      {/* Output format */}
      <div className="mb-1">
        <label className="block mb-1">Format:</label>
        <select
            value={options.format}
            onChange={e =>
              onChange({ format: e.target.value as ResizeFormOptions["format"] })
            }
          className="bg-gray-800 border border-gray-700 rounded px-2 py-1"
        >
          {(["Keep original", "JPEG", "PNG", "WebP"] as const).map(f => (
            <option key={f} value={f}>{f}</option>
          ))}
        </select>
      </div>
    </div>
  );
}
