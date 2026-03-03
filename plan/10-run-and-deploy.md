# Step 10 — Run Locally & Optional Docker

## Objective

Provide clear instructions and scripts to run the full application locally, plus an optional Docker Compose setup for one-command startup.

---

## Tasks

### 10.1 Prerequisites Check Script

**`scripts/check-prereqs.sh`**:
```bash
#!/bin/bash
set -e

echo "Checking prerequisites..."

# Python
if command -v python3 &>/dev/null; then
    PY_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    echo "✓ Python: $PY_VERSION"
else
    echo "✗ Python 3.11+ is required. Install: https://python.org"
    exit 1
fi

# Node
if command -v node &>/dev/null; then
    NODE_VERSION=$(node --version)
    echo "✓ Node.js: $NODE_VERSION"
else
    echo "✗ Node.js 18+ is required. Install: https://nodejs.org"
    exit 1
fi

# FFmpeg
if command -v ffmpeg &>/dev/null; then
    FF_VERSION=$(ffmpeg -version 2>&1 | head -1)
    echo "✓ FFmpeg: $FF_VERSION"
else
    echo "✗ FFmpeg is required. Install: brew install ffmpeg (macOS) / apt install ffmpeg (Linux)"
    exit 1
fi

echo ""
echo "All prerequisites met!"
```

### 10.2 Backend Run Script

**`scripts/run-backend.sh`**:
```bash
#!/bin/bash
set -e

cd "$(dirname "$0")/../backend"

# Create virtual environment if not exists
if [ ! -d ".venv" ]; then
    echo "Creating Python virtual environment..."
    python3 -m venv .venv
fi

# Activate
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt --quiet

# Copy env file if not exists
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "Created .env from .env.example"
fi

# Create media directories
mkdir -p media/uploads media/outputs

# Run server
echo "Starting backend on http://localhost:8000"
echo "API docs: http://localhost:8000/api/docs"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 10.3 Frontend Run Script

**`scripts/run-frontend.sh`**:
```bash
#!/bin/bash
set -e

cd "$(dirname "$0")/../frontend"

# Install dependencies if node_modules missing
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi

# Run dev server
echo "Starting frontend on http://localhost:51111"
npm run dev
```

### 10.4 Combined Run Script

**`scripts/run-all.sh`**:
```bash
#!/bin/bash
set -e

# Check prerequisites first
"$(dirname "$0")/check-prereqs.sh"

echo ""
echo "Starting TinyMedia..."
echo "====================="

# Start backend in background
"$(dirname "$0")/run-backend.sh" &
BACKEND_PID=$!

# Wait for backend to be ready
echo "Waiting for backend..."
for i in {1..30}; do
    if curl -s http://localhost:8000/api/health > /dev/null 2>&1; then
        echo "Backend ready!"
        break
    fi
    sleep 1
done

# Start frontend
"$(dirname "$0")/run-frontend.sh" &
FRONTEND_PID=$!

echo ""
echo "════════════════════════════════════════"
echo "  TinyMedia is running!"
echo "  Frontend: http://localhost:51111"
echo "  Backend:  http://localhost:8000"
echo "  API Docs: http://localhost:8000/api/docs"
echo "════════════════════════════════════════"
echo ""
echo "Press Ctrl+C to stop both servers"

# Trap Ctrl+C to kill both processes
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM
wait
```

### 10.5 Optional Docker Compose Setup

**`docker-compose.yml`**:
```yaml
version: "3.9"

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    ports:
      - "8000:8000"
    volumes:
      - ./backend/media:/app/media
    environment:
      - HOST=0.0.0.0
      - PORT=8000
      - UPLOAD_DIR=/app/media/uploads
      - OUTPUT_DIR=/app/media/outputs

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "51111:80"
    depends_on:
      - backend
```

**`backend/Dockerfile`**:
```dockerfile
FROM python:3.11-slim

# Install FFmpeg
RUN apt-get update && apt-get install -y ffmpeg && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p media/uploads media/outputs

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**`frontend/Dockerfile`**:
```dockerfile
FROM node:18-alpine AS build

WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

**`frontend/nginx.conf`**:
```nginx
server {
    listen 80;

    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://backend:8000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        client_max_body_size 500M;
    }
}
```

### 10.6 Quick Start in README.md

```markdown
## Quick Start (Local)

### Prerequisites
- Python 3.11+
- Node.js 18+
- FFmpeg (`brew install ffmpeg` on macOS)

### Option 1: Run scripts
chmod +x scripts/*.sh
./scripts/run-all.sh

### Option 2: Manual
# Terminal 1 — Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
npm install
npm run dev

### Option 3: Docker
docker compose up --build

Open: http://localhost:51111
```

---

## Acceptance Criteria

- [ ] `./scripts/run-all.sh` starts both servers and app is usable at `localhost:51111`
- [ ] `./scripts/check-prereqs.sh` reports missing tools clearly
- [ ] Backend creates `media/` directories automatically
- [ ] Frontend proxies `/api` calls to backend successfully
- [ ] `docker compose up --build` produces a working app (if Docker installed)
- [ ] `Ctrl+C` on `run-all.sh` cleanly stops both servers
- [ ] README quick-start instructions are copy-pasteable and work

---

## Files Created

| File                        | Purpose                                    |
| --------------------------- | ------------------------------------------ |
| `scripts/check-prereqs.sh`  | Verify Python, Node, FFmpeg installed      |
| `scripts/run-backend.sh`    | Start backend with venv + deps             |
| `scripts/run-frontend.sh`   | Start frontend with npm install + dev      |
| `scripts/run-all.sh`        | One-command startup for both               |
| `docker-compose.yml`        | Docker orchestration (optional)            |
| `backend/Dockerfile`        | Backend container with FFmpeg              |
| `frontend/Dockerfile`       | Frontend build + nginx container           |
| `frontend/nginx.conf`       | Nginx reverse proxy config                 |
| `README.md`                 | Quick start instructions                   |
