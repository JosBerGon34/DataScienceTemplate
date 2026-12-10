#!/usr/bin/env bash
set -euo pipefail

# Resolve repository root regardless of current working directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="${1:-${PROJECT_ROOT:-$(cd "${SCRIPT_DIR}/.." && pwd)}}"
PROJECT_ROOT="$(cd "$PROJECT_ROOT" && pwd)"
cd "$PROJECT_ROOT"

VENV_DIR="${VENV_DIR:-.venv-core}"
KERNEL_NAME="${KERNEL_NAME:-ds-core}"
KERNEL_DISPLAY_NAME="${KERNEL_DISPLAY_NAME:-Python 3.13 (DS Core)}"

# 1. Detect Python 3.13 (supports Linux and Windows Git Bash / py launcher)
if command -v python3.13 >/dev/null 2>&1; then
  PYTHON_BIN="python3.13"
elif command -v py >/dev/null 2>&1 && py -3.13 -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="py -3.13"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "[ERROR] No suitable Python interpreter found."
  exit 1
fi

echo "[1/4] Creating virtual environment at '${PROJECT_ROOT}/${VENV_DIR}'..."
$PYTHON_BIN -m venv "$VENV_DIR"

# 2. Resolve venv Python & Jupyter paths across Unix and Windows Git Bash
if [[ -f "${PROJECT_ROOT}/${VENV_DIR}/Scripts/python.exe" ]]; then
  VENV_PY="${PROJECT_ROOT}/${VENV_DIR}/Scripts/python.exe"
  VENV_JUPYTER="${PROJECT_ROOT}/${VENV_DIR}/Scripts/jupyter.exe"
else
  VENV_PY="${PROJECT_ROOT}/${VENV_DIR}/bin/python"
  VENV_JUPYTER="${PROJECT_ROOT}/${VENV_DIR}/bin/jupyter"
fi

echo "[2/4] Upgrading pip, setuptools, and wheel..."
"$VENV_PY" -m pip install --upgrade pip setuptools wheel

echo "[3/4] Installing JupyterLab, ipykernel, and project dependencies..."
"$VENV_PY" -m pip install --upgrade jupyterlab ipykernel

if [[ -f "${PROJECT_ROOT}/pyproject.toml" ]]; then
  "$VENV_PY" -m pip install -e ".[core]" || "$VENV_PY" -m pip install -e .
elif [[ -f "${PROJECT_ROOT}/requirements.txt" ]]; then
  "$VENV_PY" -m pip install -r "${PROJECT_ROOT}/requirements.txt"
fi

echo "[4/4] Registering Jupyter kernel '${KERNEL_NAME}'..."
"$VENV_PY" -m ipykernel install --user --name "$KERNEL_NAME" --display-name "$KERNEL_DISPLAY_NAME"

echo "[OK] Workspace ready!"
echo "     Python    : $("$VENV_PY" --version)"
echo "     JupyterLab: $("$VENV_JUPYTER" --version | head -n 1)"
echo "     Kernel    : ${KERNEL_NAME} (${KERNEL_DISPLAY_NAME})"
