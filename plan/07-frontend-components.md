# Step 7 — Frontend UI Components

## Objective

Build all React UI components: layout, file upload dropzone, compression options panel, progress indicator, and result/download card.

---

## Tasks

### 7.1 `src/App.tsx` — Root Layout

Main application shell with header, content area, and job list.

```
┌──────────────────────────────────────────────────┐
│  TinyMedia                                [health]│
├──────────────────────────────────────────────────┤
│                                                    │
│  ┌──────────────────────────────────────────┐    │
│  │         Drop files here or click          │    │
│  │         to upload video / image           │    │
│  │                                           │    │
│  │         Supported: mp4, mov, jpg, png...  │    │
│  └──────────────────────────────────────────┘    │
│                                                    │
│  ┌─ Compression Options ──────────────────────┐  │
│  │  Quality: [High] [Medium] [Low] [Tiny]     │  │
│  │  Resolution: [Original ▼]                   │  │
│  │  Format: [MP4 ▼] / [WebP ▼]               │  │
│  │                                             │  │
│  │             [ Compress ]                    │  │
│  └─────────────────────────────────────────────┘  │
│                                                    │
│  ┌─ Results ────────────────────────────────────┐ │
│  │  ┌────────────────────────────────────────┐  │ │
│  │  │ video.mp4  120MB → 15MB  (-87.5%)  [↓] │  │ │
│  │  └────────────────────────────────────────┘  │ │
│  │  ┌────────────────────────────────────────┐  │ │
│  │  │ photo.jpg  8.2MB → 1.1MB (-86.6%) [↓]  │  │ │
│  │  └────────────────────────────────────────┘  │ │
│  └──────────────────────────────────────────────┘ │
└───────────────────────────────────────────────────┘
```

Structure:
```tsx
function App() {
  return (
    <Layout>
      <UploadZone onFilesSelected={handleFiles} />
      <CompressionOptions ... />
      <FileList files={selectedFiles} onRemove={handleRemove} />
      <button onClick={handleCompress}>Compress</button>
      {jobs.map(job => (
        <ResultCard key={job.job_id} job={job} />
      ))}
    </Layout>
  );
}
```

### 7.2 `src/components/Layout.tsx` — App Shell

```tsx
interface LayoutProps {
  children: React.ReactNode;
}

export function Layout({ children }: LayoutProps) {
  // Renders:
  // - Fixed header with app name + health status indicator (green/red dot)
  // - Centered content container (max-w-3xl)
  // - Footer with version info
}
```

Tailwind classes: `min-h-screen bg-gray-950 text-gray-100`

### 7.3 `src/components/UploadZone.tsx` — Drag & Drop File Upload

**Features:**
- Drag & drop area with visual feedback (border color change on drag-over)
- Click to open file picker
- Accept both video and image files
- Show file type icon based on MIME type
- Multiple file support
- File size validation (client-side, before upload)

```tsx
interface UploadZoneProps {
  onFilesSelected: (files: File[]) => void;
  maxSizeMB?: number;
  disabled?: boolean;
}
```

**Implementation details:**
- Use `useRef` for the hidden `<input type="file">` element
- `onDragOver`, `onDragLeave`, `onDrop` handlers for drag state
- `accept` attribute: `"video/*,image/*"`
- Client-side validation: check file extension against allowed lists
- Visual states: default, drag-over (highlighted), disabled (grayed out)

### 7.4 `src/components/CompressionOptions.tsx` — Settings Panel

Two modes based on detected file type:

**Video options:**
| Option      | Type     | Values                                       |
| ----------- | -------- | -------------------------------------------- |
| Quality     | Radio    | High, Medium (default), Low, Tiny            |
| Resolution  | Select   | Original (default), 1080p, 720p, 480p, 360p  |
| Format      | Select   | MP4 (default)                                |

**Image options:**
| Option          | Type     | Values                                       |
| --------------- | -------- | -------------------------------------------- |
| Quality         | Radio    | High, Medium (default), Low, Tiny            |
| Max dimension   | Select   | Original (default), 1920, 1280, 800, 400     |
| Format          | Select   | Keep original, JPEG, PNG, WebP               |
| Strip metadata  | Checkbox | On (default)                                 |

```tsx
interface CompressionOptionsProps {
  mediaType: "video" | "image" | null;
  videoOptions: CompressVideoOptions;
  imageOptions: CompressImageOptions;
  onVideoOptionsChange: (opts: Partial<CompressVideoOptions>) => void;
  onImageOptionsChange: (opts: Partial<CompressImageOptions>) => void;
}
```

### 7.5 `src/components/ProgressBar.tsx` — Upload & Compression Progress

Shows two phases:
1. **Upload phase**: Tracks bytes uploaded via Axios `onUploadProgress`
2. **Processing phase**: Polls job status, shows spinner

```tsx
interface ProgressBarProps {
  phase: "idle" | "uploading" | "processing" | "completed" | "failed";
  uploadProgress: number;  // 0-100
  filename: string;
}
```

Visual: Animated gradient bar, percentage text, phase label.

### 7.6 `src/components/ResultCard.tsx` — Compression Result

Displays after a job completes:
- Original filename + size
- Compressed size + savings percentage
- Compression ratio as a visual bar
- Download button
- Preview thumbnail (for images)
- Error message (if failed)

```tsx
interface ResultCardProps {
  job: Job;
}
```

**Key interactions:**
- Download button → `window.open('/api/download/{filename}')`
- Failed jobs → show error in red with retry option

### 7.7 `src/components/FileList.tsx` — Selected Files Queue

Shows files selected for compression before they're submitted:
- File name + size + type icon
- Remove button (×)
- Status indicator per file

```tsx
interface FileListProps {
  files: File[];
  onRemove: (index: number) => void;
}
```

---

## Component Hierarchy

```
App
├── Layout
│   ├── Header (health indicator)
│   └── Main Content
│       ├── UploadZone
│       ├── FileList (selected files)
│       ├── CompressionOptions
│       │   ├── VideoOptions (if video selected)
│       │   └── ImageOptions (if image selected)
│       ├── CompressButton
│       ├── ProgressBar (during processing)
│       └── ResultCard[] (completed jobs)
```

---

## Acceptance Criteria

- [ ] Drag and drop works: files dropped onto zone trigger `onFilesSelected`
- [ ] Click-to-upload opens native file picker
- [ ] Quality radio buttons toggle correctly, only one active at a time
- [ ] Options panel switches between video/image modes based on file type
- [ ] Progress bar animates smoothly from 0% to 100%
- [ ] Result card shows correct sizes and savings percentage
- [ ] Download button triggers file download
- [ ] Responsive layout: usable on screens ≥ 768px wide
- [ ] Dark theme: all components use dark background with light text

---

## Files Created

| File                                     | Purpose                                     |
| ---------------------------------------- | ------------------------------------------- |
| `frontend/src/App.tsx`                   | Root component with state management         |
| `frontend/src/components/Layout.tsx`     | App shell (header, content, footer)          |
| `frontend/src/components/UploadZone.tsx` | Drag & drop file upload area                 |
| `frontend/src/components/CompressionOptions.tsx` | Quality/resolution/format settings   |
| `frontend/src/components/ProgressBar.tsx`| Upload & processing progress indicator       |
| `frontend/src/components/ResultCard.tsx` | Compression result with download             |
| `frontend/src/components/FileList.tsx`   | Selected files queue before compression      |
