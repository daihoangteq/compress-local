# Step 1 — Project Setup & Configuration

## Objective

Initialize the monorepo structure, configure git, create both `backend/` and `frontend/` directories with their respective tooling configs.

---

## Tasks

### 1.1 Initialize Git repository

```bash
cd tiny/
git init
```

### 1.2 Create root `.gitignore`

Must cover:
- Python: `__pycache__/`, `*.pyc`, `.venv/`, `*.egg-info/`
- Node: `node_modules/`, `dist/`, `.env`
- Media temp files: `backend/media/`
- IDE: `.vscode/`, `.idea/`

### 1.3 Create root `README.md`

Provide:
- Project description (1-2 sentences)
- Prerequisites list (Python 3.11+, Node 18+, FFmpeg)
- Quick-start commands for both backend and frontend
- Architecture summary (link to `plan/00-OVERVIEW.md`)

### 1.4 Scaffold backend directory

```
backend/
├── app/
│   ├── __init__.py
│   ├── routers/
│   │   └── __init__.py
│   ├── services/
│   │   └── __init__.py
│   ├── models/
│   │   └── __init__.py
│   ├── utils/
│   │   └── __init__.py
│   └── tasks/
│       └── __init__.py
├── tests/
│   └── __init__.py
├── media/            ← gitignored, created at runtime
├── requirements.txt
├── pyproject.toml
└── .env.example
```

### 1.5 `requirements.txt`

```
fastapi>=0.110.0
uvicorn[standard]>=0.29.0
python-multipart>=0.0.9
ffmpeg-python>=0.2.0
Pillow>=10.3.0
pydantic>=2.7.0
pydantic-settings>=2.2.0
python-dotenv>=1.0.0
aiofiles>=23.2.0
pytest>=8.1.0
httpx>=0.27.0
```

### 1.6 `pyproject.toml`

Minimum config:
- `[project]` section: name = `tinymedia-backend`, version, python_requires >= 3.11
- `[tool.pytest.ini_options]`: testpaths = `["tests"]`
- `[tool.ruff]`: line-length = 100, select common rules

### 1.7 `.env.example`

```env
# Server
HOST=0.0.0.0
PORT=8000
DEBUG=true

# Storage
UPLOAD_DIR=./media/uploads
OUTPUT_DIR=./media/outputs

# Limits
MAX_FILE_SIZE_MB=500
ALLOWED_VIDEO_EXTENSIONS=.mp4,.mov,.avi,.mkv,.webm,.flv
ALLOWED_IMAGE_EXTENSIONS=.jpg,.jpeg,.png,.webp,.gif,.bmp,.tiff
```

### 1.8 Scaffold frontend directory

Will be done properly in Step 6 with `npm create vite@latest`. For now, reserve the folder:

```
frontend/   ← empty, populated in Step 6
```

---

## Acceptance Criteria

- [ ] `git status` shows clean working tree after initial commit
- [ ] `backend/` has all `__init__.py` files so Python treats subfolders as packages
- [ ] `requirements.txt` is installable: `pip install -r requirements.txt`
- [ ] `.gitignore` correctly ignores `__pycache__`, `node_modules`, `media/`
- [ ] `.env.example` documents all expected environment variables

---

## Files Created in This Step

| File                            | Purpose                              |
| ------------------------------- | ------------------------------------ |
| `.gitignore`                    | Git ignore rules                     |
| `README.md`                     | Project documentation                |
| `backend/requirements.txt`      | Python dependencies                  |
| `backend/pyproject.toml`        | Python project metadata & tooling    |
| `backend/.env.example`          | Environment variable template        |
| `backend/app/__init__.py`       | Package marker                       |
| `backend/app/routers/__init__.py` | Package marker                     |
| `backend/app/services/__init__.py` | Package marker                    |
| `backend/app/models/__init__.py`  | Package marker                     |
| `backend/app/utils/__init__.py`   | Package marker                     |
| `backend/app/tasks/__init__.py`   | Package marker                     |
| `backend/tests/__init__.py`      | Package marker                      |
