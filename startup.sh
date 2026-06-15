#!/bin/sh
set -e

ACTUAL_PORT="${PORT:-8000}"
# DASHBOARD_URL is now unused — agents and API share the same process.
# Kept for backwards compatibility with any tooling that reads it.
export DASHBOARD_URL="http://localhost:${ACTUAL_PORT}/events"

if [ -d "/data" ]; then
  export DB_PATH="/data/events.db"
  echo "[ARGUS] Using persistent volume at /data/events.db"
else
  export DB_PATH="events.db"
fi

echo "[ARGUS] Starting on port ${ACTUAL_PORT}..."
exec uv run python -m backend.main
