export interface WebpFormOptions {
  quality: number;
  lossless: boolean;
  stripMetadata: boolean;
  preserveAnimation: boolean;
}

interface WebpOptionsProps {
  options: WebpFormOptions;
  onChange: (options: WebpFormOptions) => void;
  onSubmit?: () => void;
  isProcessing: boolean;
  isGif: boolean;
}

function ToggleRow({
  id,
  label,
  description,
  checked,
  disabled,
  onChange,
}: {
  id: string;
  label: string;
  description: string;
  checked: boolean;
  disabled: boolean;
  onChange: (v: boolean) => void;
}) {
  return (
    <label
      htmlFor={id}
      className="flex items-center justify-between gap-4 cursor-pointer select-none"
    >
      <div>
        <p className="text-sm font-medium text-gray-200">{label}</p>
        <p className="text-xs text-gray-400 mt-0.5">{description}</p>
      </div>
      {/* Toggle switch */}
      <div className="relative shrink-0">
        <input
          id={id}
          type="checkbox"
          className="sr-only peer"
          checked={checked}
          disabled={disabled}
          onChange={(e) => onChange(e.target.checked)}
        />
        <div className="w-10 h-6 bg-gray-600 rounded-full peer-checked:bg-blue-600 peer-disabled:opacity-40 transition-colors duration-200" />
        <div className="absolute top-1 left-1 w-4 h-4 bg-white rounded-full shadow transition-transform duration-200 peer-checked:translate-x-4 pointer-events-none" />
      </div>
    </label>
  );
}

export function WebpOptions({
  options,
  onChange,
  isProcessing,
  isGif,
}: WebpOptionsProps) {
  function set<K extends keyof WebpFormOptions>(
    key: K,
    value: WebpFormOptions[K],
  ) {
    onChange({ ...options, [key]: value });
  }

  const sliderDisabled = options.lossless || isProcessing;

  return (
    <div className="bg-gray-900 rounded-lg p-4 mb-6 w-full space-y-5">
      {/* Quality slider */}
      <div>
        <div className="flex items-center justify-between mb-2">
          <label
            htmlFor="webp-quality"
            className="text-sm font-medium text-gray-200"
          >
            Quality
          </label>
          <span
            className={`text-sm font-semibold tabular-nums px-2 py-0.5 rounded ${
              sliderDisabled
                ? "bg-gray-700 text-gray-500"
                : "bg-blue-900 text-blue-300"
            }`}
          >
            {options.lossless ? "—" : options.quality}
          </span>
        </div>
        <input
          id="webp-quality"
          type="range"
          min={0}
          max={100}
          step={1}
          value={options.quality}
          disabled={sliderDisabled}
          onChange={(e) => set("quality", Number(e.target.value))}
          className="w-full accent-blue-500 disabled:opacity-40 cursor-pointer disabled:cursor-not-allowed"
          aria-label="WebP quality"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={options.quality}
          aria-disabled={sliderDisabled}
        />
        <div className="flex justify-between text-xs text-gray-500 mt-1">
          <span>0 — smallest</span>
          <span>100 — best</span>
        </div>
        {options.lossless && (
          <p className="text-xs text-amber-400 mt-1">
            Quality setting is ignored in lossless mode.
          </p>
        )}
      </div>

      <div className="border-t border-gray-800" />

      {/* Lossless toggle */}
      <ToggleRow
        id="webp-lossless"
        label="Lossless encoding"
        description="Zero quality loss — produces a larger file"
        checked={options.lossless}
        disabled={isProcessing}
        onChange={(v) => set("lossless", v)}
      />

      {/* Strip metadata toggle */}
      <ToggleRow
        id="webp-strip-meta"
        label="Strip metadata"
        description="Remove EXIF / XMP / GPS data"
        checked={options.stripMetadata}
        disabled={isProcessing}
        onChange={(v) => set("stripMetadata", v)}
      />

      {/* Preserve animation — shown only for GIF inputs */}
      {isGif && (
        <ToggleRow
          id="webp-animation"
          label="Preserve animation"
          description="Keep all frames as an animated WebP"
          checked={options.preserveAnimation}
          disabled={isProcessing}
          onChange={(v) => set("preserveAnimation", v)}
        />
      )}
    </div>
  );
}
