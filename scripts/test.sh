#!/usr/bin/env sh
set -eu

TEST_PYTHON="python3"
if [ -x ".venv/bin/python" ]; then
  TEST_PYTHON=".venv/bin/python"
fi
"$TEST_PYTHON" -m pytest backend/tests -q
cd frontend
npm run build
npm audit --audit-level=high
