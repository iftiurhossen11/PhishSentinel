#!/usr/bin/env sh
set -eu

if [ "${1:-}" = "--docker" ]; then
  docker compose up --build
  exit 0
fi

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
cd frontend
npm install
echo "Setup complete. Run './scripts/run.sh' to start PhishSentinel."
