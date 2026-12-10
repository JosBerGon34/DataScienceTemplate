#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "$PROJECT_ROOT"

EXTRAS="${1:-core}"
VENV_DIR="${VENV_DIR:-.venv-core}"
KERNEL_NAME="${KERNEL_NAME:-ds-core}"
KERNEL_DISPLAY_NAME="${KERNEL_DISPLAY_NAME:-Python 3.13 (DS Core)}"

if command -v python3.13 >/dev/null 2>&1; then
  PYTHON_BIN="python3.13"
elif command -v py >/dev/null 2>&1 && py -3.13 -c "import sys" >/dev/null 2>&1; then
  PYTHON_BIN="py -3.13"
elif command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
else
  echo "[ERROR] Python interpreter not found."
  exit 1
fi

echo "[1/4] Creating virtual environment at '${PROJECT_ROOT}/${VENV_DIR}'..."
"$PYTHON_BIN" -m venv "$VENV_DIR"

if [[ -f "${PROJECT_ROOT}/${VENV_DIR}/Scripts/python.exe" ]]; then
  VENV_PY="${PROJECT_ROOT}/${VENV_DIR}/Scripts/python.exe"
else
  VENV_PY="${PROJECT_ROOT}/${VENV_DIR}/bin/python"
fi

echo "[2/4] Upgrading pip, setuptools, and wheel..."
"$VENV_PY" -m pip install --upgrade pip setuptools wheel

echo "[3/4] Installing project dependencies from pyproject.toml [${EXTRAS}]..."
if [[ -f "${PROJECT_ROOT}/pyproject.toml" ]]; then
  "$VENV_PY" -m pip install -e ".[${EXTRAS}]" || "$VENV_PY" -m pip install -e .
else
  echo "[WARN] pyproject.toml not found; installing base ipykernel/jupyterlab only."
  "$VENV_PY" -m pip install jupyterlab ipykernel
fi

echo "[4/4] Registering Jupyter kernel '${KERNEL_NAME}'..."
"$VENV_PY" -m ipykernel install --user --name "$KERNEL_NAME" --display-name "$KERNEL_DISPLAY_NAME"

echo "[OK] venv + ipykernel ready for '${KERNEL_NAME}'."
