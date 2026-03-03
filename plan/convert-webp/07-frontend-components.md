# Step 7 — Frontend Component: `WebpOptions.tsx`

## Goal

Create `frontend/src/components/WebpOptions.tsx` — the UI panel that lets users
configure WebP conversion settings before submitting. It renders:

- A **quality slider** (0–100) with live numeric readout — disabled when lossless mode is on
- A **Lossless toggle** (checkbox / switch)
- A **Strip metadata** toggle (checkbox / switch)
- A **Preserve animation** informational toggle (shown only when the uploaded file is a GIF)
- A **Convert** button

The component is **controlled** — all state lives in `App.tsx` via `useWebpConvert`
and is passed down as props.

---

## File to create

**`frontend/src/components/WebpOptions.tsx`**

---

## Props interface

```typescript
export interface WebpFormOptions {
  quality: number;          // 0–100
  lossless: boolean;
  stripMetadata: boolean;
  preserveAnimation: boolean;
}

interface WebpOptionsProps {
  options: WebpFormOptions;
  onChange: (options: WebpFormOptions) => void;
  onSubmit: () => void;
  isProcessing: boolean;
  isGif: boolean;           // true when the selected file is a GIF — shows animation toggle
}
```

---

## Full implementation

```tsx
import React from "react";

export interface WebpFormOptions {
  quality: number;
  lossless: boolean;
  stripMetadata: boolean;
  preserveAnimation: boolean;
}

interface WebpOptionsProps {
  options: WebpFormOptions;
  onChange: (options: WebpFormOptions) => void;
  onSubmit: () => void;
  isProcessing: boolean;
  isGif: boolean;
}

export function WebpOptions({
  options,
  onChange,
  onSubmit,
  isProcessing,
  isGif,
}: WebpOptionsProps) {
  function set<K extends keyof WebpFormOptions>(key: K, value: WebpFormOptions[K]) {
    onChange({ ...options, [key]: value });
  }

  return (
    <div className="webp-options">
      <h3 className="webp-options__title">Convert to WebP</h3>

      {/* Quality slider */}
      <div className="webp-options__row">
        <label htmlFor="webp-quality" className="webp-options__label">
          Quality
          <span className="webp-options__badge">{options.quality}</span>
        </label>
        <input
          id="webp-quality"
          type="range"
          min={0}
          max={100}
          step={1}
          value={options.quality}
          disabled={options.lossless || isProcessing}
          onChange={(e) => set("quality", Number(e.target.value))}
          className="webp-options__slider"
          aria-label="WebP quality"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={options.quality}
          aria-disabled={options.lossless}
        />
        <div className="webp-options__range-labels">
          <span>0 — smallest</span>
          <span>100 — best</span>
        </div>
        {options.lossless && (
          <p className="webp-options__hint">
            Quality slider is disabled in lossless mode.
          </p>
        )}
      </div>

      {/* Lossless toggle */}
      <div className="webp-options__row webp-options__row--toggle">
        <label htmlFor="webp-lossless" className="webp-options__label">
          Lossless encoding
          <span className="webp-options__subtext">
            Zero quality loss — larger file size
          </span>
        </label>
        <input
          id="webp-lossless"
          type="checkbox"
          checked={options.lossless}
          disabled={isProcessing}
          onChange={(e) => set("lossless", e.target.checked)}
          className="webp-options__checkbox"
        />
      </div>

      {/* Strip metadata toggle */}
      <div className="webp-options__row webp-options__row--toggle">
        <label htmlFor="webp-strip-meta" className="webp-options__label">
          Strip metadata
          <span className="webp-options__subtext">
            Remove EXIF / XMP / GPS data
          </span>
        </label>
        <input
          id="webp-strip-meta"
          type="checkbox"
          checked={options.stripMetadata}
          disabled={isProcessing}
          onChange={(e) => set("stripMetadata", e.target.checked)}
          className="webp-options__checkbox"
        />
      </div>

      {/* Preserve animation — shown only for GIF inputs */}
      {isGif && (
        <div className="webp-options__row webp-options__row--toggle">
          <label htmlFor="webp-animation" className="webp-options__label">
            Preserve animation
            <span className="webp-options__subtext">
              Keep all frames as animated WebP
            </span>
          </label>
          <input
            id="webp-animation"
            type="checkbox"
            checked={options.preserveAnimation}
            disabled={isProcessing}
            onChange={(e) => set("preserveAnimation", e.target.checked)}
            className="webp-options__checkbox"
          />
        </div>
      )}

      {/* Submit */}
      <button
        type="button"
        onClick={onSubmit}
        disabled={isProcessing}
        className="webp-options__submit"
        aria-busy={isProcessing}
      >
        {isProcessing ? "Converting…" : "Convert to WebP"}
      </button>
    </div>
  );
}
```

---

## CSS class map

| Class                             | Element                                   |
|-----------------------------------|-------------------------------------------|
| `.webp-options`                   | Container `<div>`                         |
| `.webp-options__title`            | Section heading `<h3>`                    |
| `.webp-options__row`              | Each option row `<div>`                   |
| `.webp-options__row--toggle`      | Modifier for checkbox rows (flex layout)  |
| `.webp-options__label`            | `<label>` element                         |
| `.webp-options__badge`            | Quality number next to label              |
| `.webp-options__slider`           | Range `<input>`                           |
| `.webp-options__range-labels`     | Min/max hint below the slider             |
| `.webp-options__hint`             | Secondary hint text (disabled state)      |
| `.webp-options__subtext`          | Descriptive sub-text inside label         |
| `.webp-options__checkbox`         | `<input type="checkbox">`                 |
| `.webp-options__submit`           | Convert button                            |

Style these in `App.css` or a co-located `WebpOptions.css` imported by the component,
following whichever convention the existing components use (e.g., `CompressionOptions`
or `ResizeOptions`).

---

## Accessibility checklist

- Every interactive element has an associated `<label>` with a matching `htmlFor` / `id`.
- The slider has `aria-valuemin`, `aria-valuemax`, `aria-valuenow`, and `aria-disabled`.
- The submit button has `aria-busy` set to `true` during processing.
- Disabled controls use the native `disabled` attribute (not just visual styling).

---

## Design decisions

### Why `isGif` prop instead of checking inside the component?

The file selection lives in `App.tsx`. Passing a derived boolean keeps `WebpOptions`
free from file-knowledge and makes it trivially testable in isolation with a simple
prop.

### Why quality as `number` not `string`?

The range input's `value` and `onChange` naturally operate on numbers. Converting to
string only at the FormData layer (Step 6) centralizes the serialization concern.

### Controlled component pattern

`WebpOptions` owns no local state. All changes call `onChange` which updates
`App.tsx` state via `setWebpOptions`. This mirrors the existing `CompressionOptions`
and `ResizeOptions` patterns in the codebase.
