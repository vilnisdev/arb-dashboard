#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

trap "kill 0" EXIT

echo "Starting backend..."
cd "$SCRIPT_DIR/backend"
uvicorn main:app --reload --port 8000 2>&1 | sed 's/^/[backend] /' &

sleep 3  # wait for backend to be ready

echo "Starting frontend..."
cd "$SCRIPT_DIR/frontend"
npm run dev 2>&1 | sed 's/^/[frontend] /' &

echo "[backend]  http://localhost:8000"
echo "[frontend] http://localhost:3000"
echo "Press Ctrl+C to stop both."

wait
