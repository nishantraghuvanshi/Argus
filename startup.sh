#!/bin/sh
set -e

# Use persistent volume for SQLite if available, otherwise use local dir
if [ -d "/data" ]; then
  export DB_PATH="/data/events.db"
  echo "[ARGUS] Using persistent volume at /data/events.db"
else
  export DB_PATH="events.db"
fi

echo "[ARGUS] Starting agents..."
uv run python -m backend.main &

echo "[ARGUS] Starting API on port ${PORT:-8000}..."
exec uv run uvicorn backend.api.main:app \
    --host 0.0.0.0 \
    --port "${PORT:-8000}"
