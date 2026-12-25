#!/usr/bin/env sh
set -eu

if [ "${1:-}" = "--docker" ]; then
  docker compose up --build
  exit 0
fi

if ! command -v node >/dev/null 2>&1 || ! node -e 'const [major, minor] = process.versions.node.split(".").map(Number); process.exit((major === 20 && minor >= 19) || (major >= 22 && (major > 22 || minor >= 12)) ? 0 : 1)'; then
  echo "Node.js 20.19+ or 22.12+ is required." >&2
  exit 1
fi

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-dev.txt
cd frontend
npm ci
echo "Setup complete. Run './scripts/run.sh' to start PhishSentinel."
