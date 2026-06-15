#!/bin/sh
set -e

# Resolve the actual port Railway (or any host) assigns.
# Agents post events to DASHBOARD_URL — it must match the port uvicorn binds.
ACTUAL_PORT="${PORT:-8000}"
export DASHBOARD_URL="http://localhost:${ACTUAL_PORT}/events"
echo "[ARGUS] DASHBOARD_URL=${DASHBOARD_URL}"

# Use persistent volume for SQLite if available, otherwise use local dir
if [ -d "/data" ]; then
  export DB_PATH="/data/events.db"
  echo "[ARGUS] Using persistent volume at /data/events.db"
else
  export DB_PATH="events.db"
fi

echo "[ARGUS] Starting agents..."
uv run python -m backend.main &

echo "[ARGUS] Starting API on port ${ACTUAL_PORT}..."
exec uv run uvicorn backend.api.main:app \
    --host 0.0.0.0 \
    --port "${ACTUAL_PORT}"
