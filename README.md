🧪 Data Science Workflows Template

> **Cross-platform project template** for end-to-end **Data Science & ML pipelines**, relational storage (`DuckDB`), interactive web deployments (`Dash` / `Flask` / `FastAPI`),
> and **AI-assisted differential self-learning (`contextknowledge/`)**.

```text
┌──────────────────────────────────────────────────────────────────────────────────────┐
│                              WORKFLOW ARCHITECTURE                                   │
│                                                                                      │
│  [1. Host & Venv Setup] ──► [2. Pipelines & Notebooks] ──► [3. Web Apps & Serving]   │
│   scripts/bootstrap_*        notebooks/ + src/steps/        src/apps_{dash,flask,fapi}│
│   .venv-core + ds-core       temp/*.duckdb + persisted/                              │
│                                                                                      │
│  [4. Self-Learning Loop] ──► contextknowledge/iterador.py                            │
│   Target Repo / Branch ────► 00_MASTER_CONTEXT.md + 01..05 Shards ──► background/theory│
└──────────────────────────────────────────────────────────────────────────────────────┘
🗂️ Repository StructurePlaintext<repo-root>/
├── background/
│   ├── Sheets/                 # Quick-reference cheat sheets
│   ├── manuals/                # Operational & environment setup manuals
│   └── theory/                 # Your reference theory library (*.md) used as baseline
├── contextknowledge/
│   ├── iterador.py             # Priority-ordered context mosaic & prompt generator
│   ├── personalprofile.md      # Your technical background, habits & learning goals
│   ├── systemprompt.md         # Master Theory synthesis rules for cloud LLMs
│   ├── owncontext/             # Default folder for auditing your own repo/branch
│   └── othercontext/           # Default folder for learning from external repos
├── docs/                       # Documentation (GitHub Pages ready)
├── notebooks/                  # Step-by-step notebooks (start from 00_ProjectTemplate.ipynb)
├── persisted/
│   ├── dictionaries/           # Saved schemas, mappings & catalogs (*.json)
│   ├── framework/              # Reusable framework artifacts
│   └── models/                 # Serialized model bundles (*.joblib)
├── scripts/
│   ├── bootstrap_jupy.sh       # Host & Jupyter client bootstrap (Linux / Git Bash)
│   ├── bootstrap_jupy.ps1      # Host & Jupyter client bootstrap (Windows PowerShell)
│   ├── venv_kernel_setup.sh    # .venv-core + extras + Jupyter kernel (Linux / Git Bash)
│   └── venv_kernel_setup.ps1   # .venv-core + extras + Jupyter kernel (Windows PowerShell)
├── src/
│   ├── __init__.py
│   ├── paths.py                # OS-agnostic ROOT_DIR anchoring & workspace setup
│   ├── steps/                  # Modular pipeline steps & orchestrators
│   ├── apps_dash/              # Plotly Dash application sandbox
│   ├── apps_flask/             # Flask REST API + frontend sandbox
│   └── apps_fapi/              # FastAPI microservice sandbox
├── temp/                       # Local DuckDB databases & staging files (gitignored)
├── web/                        # Static web assets
├── .gitignore
└── pyproject.toml              # Modular dependency groups (core, data, ml, web, dev)
🚀 Part 1 — Installing the Environment From ScratchPlaintext[Step 0: Check Tools] ──► [Step 1: Clone / Git Init] ──► [Step 2: Host Bootstrap]
                                                                    │
[Step 4: Open Jupyter] ◄── [Step 3: Verify Kernel] ◄── [Step 2B: .venv-core + Extras]
Step 0 — Prerequisites CheckBefore running any script, make sure your machine has:Git installed (git --version)
with user.name and user.email configured.Python 3.13 (recommended)
available in PATH (or via py on Windows).Chromium (or Chrome/Edge) installed if you want a local browser window for JupyterLab.Terminal choice on Windows 11:
 Use Git Bash for .sh
scripts or PowerShell for .ps1 scripts.Step 1 — Clone Your New Repository (or Initialize Local Git)If you created a repo using GitHub's "Use this template" button:Bashgit clone <YOUR_NEW_REPO_URL>
cd <your-repo-folder>
If you downloaded the folder locally without Git history:Bashgit init
git branch -M main
Step 2 — Run Host Bootstrap & Build .venv-coreOption A — Linux / macOS / Windows Git Bash (.sh)Grant execution permissions and run host bootstrap:Bashchmod +x scripts/bootstrap_jupy.sh scripts/venv_kernel_setup.sh
./scripts/bootstrap_jupy.sh
Create .venv-core, install dependencies, and register the Jupyter kernel:Bash# Minimal core installation (pandas, numpy, duckdb, jupyterlab)
./scripts/venv_kernel_setup.sh core
Option B — Windows PowerShell (.ps1)Run host bootstrap:PowerShell.\scripts\bootstrap_jupy.ps1
Create .venv-core and register the Jupyter kernel:PowerShell.\scripts\venv_kernel_setup.ps1 -Extras "core"
Optional: Install Extra Dependency Groups (pyproject.toml)You can install additional workflow stacks inside .venv-core at any time:
Extra GroupIncluded StackInstall Command (Linux / Git Bash)corenumpy, pandas, duckdb, jupyterlab, ipykernel.venv-core/bin/python -m pip install
-e ".[core]"dataAPIs, scraping & statistical profiling helpers.venv-core/bin/python -m pip install -e ".[core,data]"mlscikit-learn, xgboost, lightgbm, scipy, statsmodels.venv-core/bin/python -m pip install
-e ".[core,ml]"webdash, flask, fastapi, uvicorn, gunicorn.venv-core/bin/python -m pip install -e ".[core,web]"allFull end-to-end stack (core,data,ml,web,dev).venv-core/bin/python -m pip install 
e ".[core,data,ml,web,dev]"(On Windows, replace .venv-core/bin/python with .venv-core\Scripts\python.exe.)Step 3 — Verify Installation & Kernel RegistrationRun these three checks from the repository root
to confirm everything points to .venv-core:Bash# 1. Confirm isolated Python interpreter
.venv-core/bin/python -c "import sys; print(sys.executable)"

# 2. Confirm JupyterLab installation
.venv-core/bin/jupyter --version

# 3. Confirm registered Jupyter kernel (e.g., ds-core)
.venv-core/bin/jupyter kernelspec list
Expected result: All paths must resolve inside <repo-root>/.venv-core/... rather than global system Python.Step 4 — Start Working in Notebooks (src/paths.py Anchoring)Launch JupyterLab:Bash.venv-core/bin/jupyter lab
Duplicate notebooks/00_ProjectTemplate.ipynb for each new step (S0.0_..., S1.0_...).Select the ds-core kernel in the top-right corner of the notebook.Keep Cell 0 anchored to src/paths.py so every path works identically across Linux, Windows, and web servers:Pythonimport sys
from pathlib import Path

root = Path.cwd().resolve().parent if Path.cwd().name == "notebooks" else Path.cwd().resolve()
if str(root / "src") not in sys.path:
    sys.path.insert(0, str(root / "src"))

from paths import setup_workspace
PATHS = setup_workspace()  # Returns ROOT, TABLES (temp/), PROCESSED (persisted/), SOURCE (src/)
🧠 Part 2 — Using contextknowledge/ for Differential Self-Learningcontextknowledge/ turns any repository,
branch, or subfolder into a priority-ordered Markdown mosaic so a cloud LLM can compare the code and data patterns in that project against your existing theory notes in
background/theory/*.md.Plaintext  INPUT SOURCE (Choose 1)                    PARSER (iterador.py)               OUTPUT MOSAIC
┌──────────────────────────┐             ┌──────────────────────────┐      ┌──────────────────────────┐
│ 1. Default folder        │             │ • Ignores .venv, cache,  │      │ context<Repo>_<Branch>/  │
│    owncontext/ or other/ │────────────►│   node_modules, binaries │─────►│ ├── 00_MASTER_CONTEXT.md │
│ 2. Local path (--source) │             │ • Samples DB/CSV/JSON    │      │ ├── 01_notebooks.md      │
│ 3. GitHub URL (--source) │             │ • AST-summarizes long .py│      │ ├── 02_data_schemas.md   │
└──────────────────────────┘             └──────────────────────────┘      │ ├── 03_src_core.md       │
                                                                           │ ├── 04_web_deploys.md    │
                                                                           │ └── 05_other_files.md    │
                                                                           └──────────────────────────┘
Step 1 — Prepare Your Baseline & Profilebackground/theory/*.md: Add your current theory notes here. The AI checks these files first so already-covered concepts are summarized in a table while missing concepts are explained in full.contextknowledge/personalprofile.md: Keep your technical background and learning goals updated so explanations match your level.contextknowledge/systemprompt.md: Enforces a single, indexed Master Theory Document structured as:Intuition $\rightarrow$ Step-by-Step Mathematical Example $\rightarrow$ Applied Python Code tied to the repo.Step 2 — Choose an Ingestion Modality & Run iterador.pyRun iterador.py with a Python interpreter that has duckdb installed (either this repo's .venv-core or another project's .venv-core):Modality 1 — Default Context Folders (owncontext/ or othercontext/)Drop a repo copy inside contextknowledge/owncontext/ (to audit your own code) or contextknowledge/othercontext/ (to study an external repo) and run:Bash.venv-core/bin/python contextknowledge/iterador.py --mode own
.venv-core/bin/python contextknowledge/iterador.py --mode other
Modality 2 — Direct Local Path (--source /path/to/project)Point directly to any local folder on your machine without copying files (automatically detects the active Git branch name):Bash.venv-core/bin/python contextknowledge/iterador.py \
  --mode own \
  --source ~/Documents/MyProject \
  --ignore-dir docs,persisted
Modality 3 — Direct GitHub URL (--source https://github.com/...)Pass a GitHub repository root, a specific branch (/tree/<branch>), or a deep subdirectory (/tree/<branch>/<subdir>):Bash.venv-core/bin/python contextknowledge/iterador.py \
  --mode other \
  --source [https://github.com/](https://github.com/)<owner>/<repo>/tree/<branch>/<subdir> \
  --branch "<optional-branch-override>"
CLI Reference TableFlagDefaultDescription--mode(required)own / owncontext (audit own code) or other / othercontext (learn from external repo).--sourceNoneLocal directory path or GitHub URL (root, /tree/<branch>, or /tree/<branch>/<subdir>).--branchNoneExplicit branch override (used for GitHub fetch and context<Repo>_<Branch>/ folder naming).--bundle-modeshardedsharded (creates 00_MASTER_CONTEXT.md + 01..05 priority shards) or single (00_FULL_BUNDLE.md).--ignore-dir[]Extra folder name(s) or relative path(s) to exclude (comma-separated or repeated flags).--csv-head8Sample rows extracted per .csv/.tsv file (and up to 5 rows per table in .duckdb/.sqlite).--max-chars18000Character cap per file before switching to structural AST summary (for .py) or truncation.--output-dircontextknowledge/context<Repo>_<Branch>Custom output directory for the generated context mosaic.Step 3 — Synthesize & Close Knowledge GapsOpen the generated folder contextknowledge/context<Repo>_<Branch>/.Upload 00_MASTER_CONTEXT.md along with the top-priority shards (01_notebooks.md, 03_src_core.md, and 02_data_schemas.md) to your cloud LLM (add 04_web_deploys.md in a follow-up turn if the repo is very large).Save the resulting Master Theory Document inside background/theory/ so future runs automatically recognize those topics as covered.🛠️ Quick TroubleshootingSymptomCauseFixPermission denied: ./scripts/bootstrap_jupy.shScript lacks executable bit on Linux/macOS.Run chmod +x scripts/*.sh before executing.ExecutionPolicy error running .ps1 on WindowsPowerShell restricts unsigned local scripts by default.Run Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass in that PowerShell session.unrecognized arguments on --ignore-dirPassing space-separated folders instead of comma-separated.Use --ignore-dir docs,persisted (comma-separated) or repeat --ignore-dir for each path.[DUCKDB_READ_NOTE: No module named 'duckdb']Running iterador.py with global Python instead of .venv-core.Launch iterador.py using .venv-core/bin/python (or the target project's .venv-core/bin/python).JupyterLab notebook cannot import pathsKernel started from notebooks/ without src/ in sys.path.Execute Cell 0 (setup_workspace()) first and verify the active kernel is ds-core.
