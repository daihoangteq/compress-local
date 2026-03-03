#!/bin/bash
set -e

echo "Checking prerequisites..."
echo ""

PASS=true

# Python
if command -v python3 &>/dev/null; then
    PY_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    echo "✓ Python: $PY_VERSION"
else
    echo "✗ Python 3.11+ is required. Install: https://python.org"
    PASS=false
fi

# Node
if command -v node &>/dev/null; then
    NODE_VERSION=$(node --version)
    echo "✓ Node.js: $NODE_VERSION"
else
    echo "✗ Node.js 18+ is required. Install: https://nodejs.org"
    PASS=false
fi

# FFmpeg
if command -v ffmpeg &>/dev/null; then
    FF_VERSION=$(ffmpeg -version 2>&1 | head -1)
    echo "✓ FFmpeg: $FF_VERSION"
else
    echo "✗ FFmpeg is required. Install: brew install ffmpeg (macOS) / apt install ffmpeg (Linux)"
    PASS=false
fi

echo ""

if [ "$PASS" = true ]; then
    echo "All prerequisites met!"
else
    echo "Some prerequisites are missing. Please install them and try again."
    exit 1
fi
