#!/usr/bin/env bash
set -euo pipefail

if [ -z "${DATABASE_URL:-}" ]; then
  echo "ERROR: DATABASE_URL is not configured." >&2
  exit 1
fi

echo "[entrypoint] Running database migrations..."
(
  cd /app/backend
  python -m alembic upgrade head
)

BACKEND_PID=""
FRONTEND_PID=""

shutdown() {
  local signal_name="${1:-SIGTERM}"
  echo "[entrypoint] Received ${signal_name}, stopping services..."
  if [ -n "${FRONTEND_PID}" ] && kill -0 "${FRONTEND_PID}" 2>/dev/null; then
    kill -TERM "${FRONTEND_PID}" 2>/dev/null || true
  fi
  if [ -n "${BACKEND_PID}" ] && kill -0 "${BACKEND_PID}" 2>/dev/null; then
    kill -TERM "${BACKEND_PID}" 2>/dev/null || true
  fi
  wait "${FRONTEND_PID}" 2>/dev/null || true
  wait "${BACKEND_PID}" 2>/dev/null || true
}

trap 'shutdown SIGTERM; exit 0' TERM
trap 'shutdown SIGINT; exit 0' INT

echo "[entrypoint] Starting backend API on 127.0.0.1:8000..."
(
  cd /app/backend
  exec python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
) &
BACKEND_PID=$!

echo "[entrypoint] Starting frontend server on 0.0.0.0:3000..."
(
  cd /app/frontend
  exec env HOSTNAME=0.0.0.0 PORT=3000 node server.js
) &
FRONTEND_PID=$!

# Wait for whichever child process exits first, then stop the remaining process and exit.
set +e
wait -n "${BACKEND_PID}" "${FRONTEND_PID}"
EXIT_CODE=$?
set -e

echo "[entrypoint] A child process exited unexpectedly (code=${EXIT_CODE}). Shutting down remaining process..." >&2
shutdown "CHILD_EXIT"

if [ "${EXIT_CODE}" -eq 0 ]; then
  exit 1
fi
exit "${EXIT_CODE}"
