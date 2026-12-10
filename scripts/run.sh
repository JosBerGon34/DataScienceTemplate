#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

VENV_DIR="${VENV_DIR:-.venv-core}"
PID_FILE="${PROJECT_ROOT}/.jupyter.pid"
LOG_FILE="${PROJECT_ROOT}/.jupyterlab.log"

if [[ -f "${PROJECT_ROOT}/${VENV_DIR}/Scripts/jupyter.exe" ]]; then
  VENV_JUPYTER="${PROJECT_ROOT}/${VENV_DIR}/Scripts/jupyter.exe"
elif [[ -f "${PROJECT_ROOT}/${VENV_DIR}/bin/jupyter" ]]; then
  VENV_JUPYTER="${PROJECT_ROOT}/${VENV_DIR}/bin/jupyter"
else
  echo "[ERROR] Jupyter not found in '${VENV_DIR}'. Run ./scripts/venv_kernel_setup.sh first."
  exit 1
fi

# Check if already running
if [[ -f "$PID_FILE" ]]; then
  OLD_PID="$(cat "$PID_FILE")"
  if kill -0 "$OLD_PID" >/dev/null 2>&1; then
    echo "[INFO] JupyterLab is already running (PID: ${OLD_PID})."
    exit 0
  else
    rm -f "$PID_FILE"
  fi
fi

rm -f "$LOG_FILE"
echo "[1/3] Starting JupyterLab from ${VENV_DIR}..."

"$VENV_JUPYTER" lab \
  --no-browser \
  --ServerApp.open_browser=False \
  >"$LOG_FILE" 2>&1 &

JUPYTER_PID=$!
echo "$JUPYTER_PID" > "$PID_FILE"

echo "[2/3] Waiting for server URL..."
URL=""
for _ in {1..25}; do
  sleep 1
  URL="$(grep -Eo 'http://(127\.0\.0\.1|localhost):[0-9]+/lab[^[:space:]]*' "$LOG_FILE" | head -n 1 || true)"
  if [[ -n "$URL" ]]; then
    break
  fi
done

if [[ -z "$URL" ]]; then
  echo "[ERROR] JupyterLab failed to start. Check ${LOG_FILE}:"
  cat "$LOG_FILE"
  rm -f "$PID_FILE"
  exit 1
fi

echo "[OK] JupyterLab running at: ${URL}"

# 3. Launch Chromium / browser client if available
echo "[3/3] Opening browser client..."
if command -v chromium >/dev/null 2>&1; then
  chromium "$URL" >/dev/null 2>&1 &
elif command -v chromium-browser >/dev/null 2>&1; then
  chromium-browser "$URL" >/dev/null 2>&1 &
elif command -v google-chrome >/dev/null 2>&1; then
  google-chrome "$URL" >/dev/null 2>&1 &
elif [[ -x "/c/Program Files/Google/Chrome/Application/chrome.exe" ]]; then
  "/c/Program Files/Google/Chrome/Application/chrome.exe" "$URL" >/dev/null 2>&1 &
elif [[ -x "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" ]]; then
  "/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe" "$URL" >/dev/null 2>&1 &
else
  echo "[WARN] No Chromium/Chrome binary detected in PATH. Open this URL manually:"
  echo "       ${URL}"
fi
