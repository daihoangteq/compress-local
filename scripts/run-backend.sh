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
    cp env.example .env
    echo "Created .env from env.example"
fi

# Create media directories
mkdir -p media/uploads media/outputs

# Run server
echo "Starting backend on http://localhost:8000"
echo "API docs: http://localhost:8000/api/docs"
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
