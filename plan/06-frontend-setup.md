# Step 6 — Frontend Setup (Vite + React + TypeScript + Tailwind)

## Objective

Scaffold the frontend application using Vite with React and TypeScript, add Tailwind CSS for styling, and configure the development proxy to the backend.

---

## Tasks

### 6.1 Create the Vite Project

```bash
cd tiny/
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```

### 6.2 Install Additional Dependencies

```bash
# Styling
npm install -D tailwindcss @tailwindcss/vite

# HTTP client with upload progress support
npm install axios

# Icons
npm install lucide-react

# Utilities
npm install clsx
```

### 6.3 Configure Tailwind CSS

**`src/index.css`**:
```css
@import "tailwindcss";
```

**`vite.config.ts`**:
```ts
import tailwindcss from "@tailwindcss/vite";
// ... add to plugins
```

### 6.4 Configure Vite Dev Proxy

**`vite.config.ts`** — Proxy `/api` requests to the FastAPI backend:

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
    },
  },
});
```

**Why proxy?**
- Avoids CORS issues in development
- Frontend calls `/api/...` as relative URLs
- Vite forwards them to `localhost:8000`
- In production, a reverse proxy (nginx) does the same

### 6.5 Configure TypeScript

**`tsconfig.json`** — Strict mode, path aliases:

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "baseUrl": ".",
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src"]
}
```

### 6.6 Create Source Directory Structure

```
frontend/src/
├── main.tsx               # App entry point
├── App.tsx                # Root component with routing/layout
├── index.css              # Tailwind imports + global styles
├── vite-env.d.ts          # Vite type declarations
├── components/            # UI components
│   └── (created in Step 7)
├── hooks/                 # Custom React hooks
│   └── (created in Step 8)
├── services/              # API client layer
│   └── (created in Step 8)
├── types/                 # TypeScript type definitions
│   └── index.ts           # Shared types
└── utils/                 # Helper functions
    └── format.ts          # File size formatting, etc.
```

### 6.7 `src/types/index.ts` — Shared TypeScript Types

```typescript
export type MediaType = "video" | "image";
export type JobStatus = "pending" | "processing" | "completed" | "failed";
export type Quality = "high" | "medium" | "low" | "tiny";
export type VideoResolution = "original" | "1080p" | "720p" | "480p" | "360p";
export type ImageMaxDimension = "original" | "1920" | "1280" | "800" | "400";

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
```

### 6.8 `src/utils/format.ts` — Formatting Utilities

```typescript
export function formatFileSize(bytes: number): string {
  if (bytes === 0) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const k = 1024;
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  const size = (bytes / Math.pow(k, i)).toFixed(i > 0 ? 1 : 0);
  return `${size} ${units[i]}`;
}

export function formatDuration(seconds: number): string {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

export function formatPercentage(value: number): string {
  return `${value.toFixed(1)}%`;
}
```

---

## Acceptance Criteria

- [ ] `npm run dev` starts Vite dev server on `http://localhost:5173`
- [ ] Tailwind CSS utility classes render correctly (test with a colored div)
- [ ] `/api/health` proxied correctly to backend (returns JSON from FastAPI)
- [ ] TypeScript compiles without errors (`npx tsc --noEmit`)
- [ ] Hot module replacement (HMR) works for `.tsx` changes
- [ ] `@/` path alias resolves correctly in imports

---

## Files Created / Modified

| File                             | Action | Purpose                              |
| -------------------------------- | ------ | ------------------------------------ |
| `frontend/vite.config.ts`       | MODIFY | Add Tailwind plugin + API proxy      |
| `frontend/tsconfig.json`        | MODIFY | Strict TS + path aliases             |
| `frontend/src/index.css`        | MODIFY | Tailwind directives                  |
| `frontend/src/types/index.ts`   | CREATE | Shared TypeScript type definitions   |
| `frontend/src/utils/format.ts`  | CREATE | File size & time formatting helpers  |
