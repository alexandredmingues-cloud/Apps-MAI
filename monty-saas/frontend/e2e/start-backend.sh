#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$(cd "$SCRIPT_DIR/../../backend" && pwd)"

if [ -x "$BACKEND_DIR/.venv/bin/python" ]; then
  PYTHON_BIN="${PYTHON_BIN:-$BACKEND_DIR/.venv/bin/python}"
else
  PYTHON_BIN="${PYTHON_BIN:-python3}"
fi

if [ "${E2E_RUN_MIGRATIONS:-0}" = "1" ]; then
  (cd "$BACKEND_DIR" && "$PYTHON_BIN" -m alembic upgrade head)
fi

cd "$BACKEND_DIR"
exec "$PYTHON_BIN" -m uvicorn app.main:app \
  --host 127.0.0.1 \
  --port "${E2E_BACKEND_PORT:-8100}"
