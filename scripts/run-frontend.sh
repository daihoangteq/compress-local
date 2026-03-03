#!/bin/bash
set -e

cd "$(dirname "$0")/../frontend"

# Install dependencies if node_modules missing
if [ ! -d "node_modules" ]; then
    echo "Installing frontend dependencies..."
    npm install
fi

# Run dev server
echo "Starting frontend on http://localhost:5173"
npm run dev
