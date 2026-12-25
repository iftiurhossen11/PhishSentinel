#!/usr/bin/env sh
set -eu

BACKEND_PYTHON="python3"
if [ -x ".venv/bin/python" ]; then
  BACKEND_PYTHON=".venv/bin/python"
fi
"$BACKEND_PYTHON" backend/app.py &
BACKEND_PID=$!
cleanup() {
  kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

cd frontend
npm run dev
