#requires -Version 5.1
$ErrorActionPreference = "Stop"

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = if ($env:PROJECT_ROOT) { $env:PROJECT_ROOT } else { (Resolve-Path (Join-Path $ScriptDir "..")).Path }
Set-Location $ProjectRoot

$VenvDir = if ($env:VENV_DIR) { $env:VENV_DIR } else { ".venv-core" }
$KernelName = if ($env:KERNEL_NAME) { $env:KERNEL_NAME } else { "ds-core" }
$KernelDisplayName = if ($env:KERNEL_DISPLAY_NAME) { $env:KERNEL_DISPLAY_NAME } else { "Python 3.13 (DS Core)" }

# 1. Locate Python 3.13 via py launcher or python in PATH
$PythonArgs = @()
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3.13 -c "import sys" 2>$null
    if ($LASTEXITCODE -eq 0) {
        $PythonArgs = @("py", "-3.13")
    }
}
if ($PythonArgs.Count -eq 0) {
    if (Get-Command python -ErrorAction SilentlyContinue) {
        $PythonArgs = @("python")
    } else {
        throw "[ERROR] No suitable Python interpreter found in PATH or 'py' launcher."
    }
}

$FullVenvPath = Join-Path $ProjectRoot $VenvDir
$VenvPy = Join-Path $FullVenvPath "Scripts\python.exe"
$VenvJupyter = Join-Path $FullVenvPath "Scripts\jupyter.exe"

Write-Host "[1/4] Creating virtual environment at '$FullVenvPath'..."
if ($PythonArgs.Count -gt 1) {
    & $PythonArgs[0] $PythonArgs[1] -m venv $VenvDir
} else {
    & $PythonArgs[0] -m venv $VenvDir
}

Write-Host "[2/4] Upgrading pip, setuptools, and wheel..."
& $VenvPy -m pip install --upgrade pip setuptools wheel

Write-Host "[3/4] Installing JupyterLab, ipykernel, and project dependencies..."
& $VenvPy -m pip install --upgrade jupyterlab ipykernel

$PyProjectPath = Join-Path $ProjectRoot "pyproject.toml"
$ReqTxtPath = Join-Path $ProjectRoot "requirements.txt"
if (Test-Path $PyProjectPath) {
    try {
        & $VenvPy -m pip install -e ".[core]"
    } catch {
        & $VenvPy -m pip install -e .
    }
} elseif (Test-Path $ReqTxtPath) {
    & $VenvPy -m pip install -r $ReqTxtPath
}

Write-Host "[4/4] Registering Jupyter kernel '$KernelName'..."
& $VenvPy -m ipykernel install --user --name $KernelName --display-name $KernelDisplayName

Write-Host "[OK] Workspace ready!"
& $VenvPy --version
& $VenvJupyter --version | Select-Object -First 1
Write-Host "Kernel    : $KernelName ($KernelDisplayName)"
