#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_HOST="${BACKEND_HOST:-0.0.0.0}"
BACKEND_PORT="${BACKEND_PORT:-8000}"
FRONTEND_HOST="${FRONTEND_HOST:-0.0.0.0}"
FRONTEND_PORT="${FRONTEND_PORT:-3000}"
CELERY_LOG_LEVEL="${CELERY_LOG_LEVEL:-info}"
LOG_DIR="${LOG_DIR:-$ROOT_DIR/logs}"

PIDS=()

require_command() {
  local command_name="$1"
  if ! command -v "$command_name" >/dev/null 2>&1; then
    echo "Missing required command: $command_name"
    exit 1
  fi
}

cleanup() {
  local exit_code=$?

  if ((${#PIDS[@]} > 0)); then
    echo
    echo "Stopping development services..."
    kill "${PIDS[@]}" 2>/dev/null || true
    wait "${PIDS[@]}" 2>/dev/null || true
  fi

  exit "$exit_code"
}

start_service() {
  local service_name="$1"
  local log_file="$2"
  shift 2

  echo "Starting ${service_name}..."
  "$@" \
    > >(tee -a "$log_file") \
    2> >(tee -a "$log_file" >&2) &
  local pid=$!
  PIDS+=("$pid")
  echo "${service_name} started (PID: ${pid}, log: ${log_file})"
}

trap cleanup EXIT INT TERM

require_command uvicorn
require_command celery
require_command npm

cd "$ROOT_DIR"
mkdir -p "$LOG_DIR"

BACKEND_LOG="$LOG_DIR/backend.log"
CELERY_LOG="$LOG_DIR/celery.log"
FRONTEND_LOG="$LOG_DIR/frontend.log"

: > "$BACKEND_LOG"
: > "$CELERY_LOG"
: > "$FRONTEND_LOG"

start_service "FastAPI" "$BACKEND_LOG" \
  uvicorn main:app --host "$BACKEND_HOST" --port "$BACKEND_PORT" --reload

start_service "Celery worker" "$CELERY_LOG" \
  celery -A app.celery.celery_app worker --loglevel="$CELERY_LOG_LEVEL"

start_service "Frontend" "$FRONTEND_LOG" \
  npm --prefix frontend run dev -- --host "$FRONTEND_HOST" --port "$FRONTEND_PORT"

echo
echo "Development stack is running:"
echo "  Backend:  http://localhost:${BACKEND_PORT}"
echo "  Frontend: http://localhost:${FRONTEND_PORT}"
echo "  Logs:"
echo "    Backend:  ${BACKEND_LOG}"
echo "    Celery:   ${CELERY_LOG}"
echo "    Frontend: ${FRONTEND_LOG}"
echo "Press Ctrl+C to stop all services."

wait -n "${PIDS[@]}"
