# TinyMedia — Video & Image Compression Web App

A local web application that compresses videos and images to tiny file sizes. Upload your media, choose compression settings, and download optimized files.

> **IMPORTANT:**
> This project requires **ffmpeg** to be installed manually on your system. It is **not installed by any project script**.
>
> - **macOS:** `brew install ffmpeg`
> - **Linux (Debian/Ubuntu):** `sudo apt-get install ffmpeg`
> - **Windows:** Download from [ffmpeg.org/download.html](https://ffmpeg.org/download.html)
>
> If ffmpeg is missing, video features will not work and you may see errors.

## Architecture

- **Frontend**: React + Vite + TypeScript + Tailwind CSS
- **Backend**: Python + FastAPI + FFmpeg + Pillow
- See [plan/00-OVERVIEW.md](plan/00-OVERVIEW.md) for full architecture details.

## Prerequisites

- **Python 3.11+** — [python.org](https://python.org)
- **Node.js 18+** — [nodejs.org](https://nodejs.org)
- **FFmpeg** — `brew install ffmpeg` (macOS) / `apt install ffmpeg` (Linux)

## Quick Start

### Option 1: Run scripts

```bash
chmod +x scripts/*.sh
./scripts/run-all.sh
```

### Option 2: Manual

```bash
# Terminal 1 — Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev
```

### Option 3: Docker

```bash
docker compose up --build
```

Then open **http://localhost:51111**

## API Documentation

Once the backend is running: **http://localhost:8000/api/docs**

## Project Structure

```
tiny/
├── backend/          Python FastAPI server
├── frontend/         React Vite client
├── scripts/          Run/setup helper scripts
├── plan/             Step-by-step implementation plans
└── docker-compose.yml
```
