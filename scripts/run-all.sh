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
