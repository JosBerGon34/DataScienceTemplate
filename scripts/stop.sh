#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

PID_FILE="${PROJECT_ROOT}/.jupyter.pid"
LOG_FILE="${PROJECT_ROOT}/.jupyterlab.log"

if [[ ! -f "$PID_FILE" ]]; then
  echo "[INFO] No running JupyterLab instance found (.jupyter.pid missing)."
  exit 0
fi

PID="$(cat "$PID_FILE")"

if kill -0 "$PID" >/dev/null 2>&1; then
  echo "[STOP] Stopping JupyterLab (PID: ${PID})..."
  kill "$PID" >/dev/null 2>&1 || true
  sleep 2
  if kill -0 "$PID" >/dev/null 2>&1 && command -v taskkill >/dev/null 2>&1; then
    taskkill //PID "$PID" //F >/dev/null 2>&1 || true
  fi
  echo "[OK] JupyterLab stopped."
else
  echo "[INFO] Process ${PID} is no longer running."
fi

rm -f "$PID_FILE" "$LOG_FILE"
