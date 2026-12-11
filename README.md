# 🧪 Data Science Workflows Template

> **Cross-platform project template** for end-to-end **Data Science & ML
> pipelines**, relational storage (`DuckDB`), interactive web apps
> (`Dash` / `Flask` / `FastAPI`), and **AI-assisted differential
> self-learning (`contextknowledge/`)**.

```text
┌──────────────────────────────────────────────────────────────────────┐
│                        WORKFLOW ARCHITECTURE                         │
│                                                                      │
│ [1. Host & Venv] ──► [2. Pipelines & NBs] ──► [3. Web Apps]          │
│  scripts/bootstrap    notebooks/ + src/        src/apps_{dash,flask} │
│  .venv-core           temp/*.duckdb            src/apps_fapi         │
│                                                                      │
│ [4. Self-Learning Loop] ──► contextknowledge/iterador.py             │
│  Target Repo / Branch ────► 00_MASTER_CONTEXT + Shards ──► theory/   │
└──────────────────────────────────────────────────────────────────────┘
```

---

## 🗂️ Repository Structure

```text
<repo-root>/
├── background/
│   ├── Sheets/               # Quick-reference cheat sheets
│   ├── manuals/              # Operational & environment manuals
│   └── theory/               # Reference theory library (*.md)
├── contextknowledge/
│   ├── iterador.py           # Context mosaic & prompt generator
│   ├── personalprofile.md    # Technical background & goals
│   ├── systemprompt.md       # Master Theory synthesis rules
│   ├── owncontext/           # Default folder for own repo audit
│   └── othercontext/         # Default folder for external repos
├── docs/                     # Documentation (GitHub Pages ready)
├── notebooks/                # Step notebooks (00_ProjectTemplate)
├── persisted/
│   ├── dictionaries/         # Saved schemas & catalogs (*.json)
│   ├── framework/            # Reusable framework artifacts
│   └── models/               # Serialized model bundles (*.joblib)
├── scripts/
│   ├── bootstrap_jupy.sh     # Host bootstrap (Linux / Git Bash)
│   ├── bootstrap_jupy.ps1    # Host bootstrap (Windows PS)
│   ├── venv_kernel_setup.sh  # .venv-core + kernel (Linux / Bash)
│   └── venv_kernel_setup.ps1 # .venv-core + kernel (Windows PS)
├── src/
│   ├── __init__.py
│   ├── paths.py              # OS-agnostic ROOT_DIR anchoring
│   ├── steps/                # Modular pipeline steps
│   ├── apps_dash/            # Plotly Dash sandbox
│   ├── apps_flask/           # Flask API/web sandbox
│   └── apps_fapi/            # FastAPI service sandbox
├── temp/                     # Local DuckDB & staging (gitignored)
├── web/                      # Static web assets
├── .gitignore
└── pyproject.toml            # Modular dependency extras
```

---

## 🚀 Part 1 — Installing the Environment From Scratch

```text
[Step 0: Prerequisites] ──► [Step 1: Clone / Init] ──► [Step 2: Bootstrap]
                                                               │
[Step 4: JupyterLab]    ◄── [Step 3: Verify Venv]  ◄── [Step 2B: .venv]
```

### Step 0 — Prerequisites Check

Before running any script, verify that your machine has:

- **Git** installed (`git --version`) with `user.name` and `user.email`.
- **Python 3.13** (recommended) in `PATH` (or via `py` on Windows).
- **Chromium** (or Chrome/Edge) installed for a local JupyterLab window.
- **Terminal on Windows 11:** Use **Git Bash** for `.sh` scripts or
  **PowerShell** for `.ps1` scripts.

---

### Step 1 — Clone Your New Repository (or Initialize Local Git)

* **If created from GitHub's *"Use this template"* button:**
  ```bash
  git clone <YOUR_NEW_REPO_URL>
  cd <your-repo-folder>
  ```
* **If working from a local folder without Git history:**
  ```bash
  git init
  git branch -M main
  ```

---

### Step 2 — Run Host Bootstrap & Build `.venv-core`

#### Option A — Linux / macOS / Windows Git Bash (`.sh`)

1. **Grant execution permissions and run host bootstrap:**
   ```bash
   chmod +x scripts/bootstrap_jupy.sh scripts/venv_kernel_setup.sh
   ./scripts/bootstrap_jupy.sh
   ```
2. **Create `.venv-core`, install dependencies, and register kernel:**
   ```bash
   # Minimal core stack (pandas, numpy, duckdb, jupyterlab)
   ./scripts/venv_kernel_setup.sh core
   ```

#### Option B — Windows PowerShell (`.ps1`)

1. **Run host bootstrap:**
   ```powershell
   .\scripts\bootstrap_jupy.ps1
   ```
2. **Create `.venv-core` and register the Jupyter kernel:**
   ```powershell
   .\scripts\venv_kernel_setup.ps1 -Extras "core"
   ```

#### Optional: Install Extra Dependency Groups (`pyproject.toml`)

| Extra | Included Stack | Install Command (Linux / Git Bash) |
| :--- | :--- | :--- |
| `core` | `numpy`, `pandas`, `duckdb`, `jupyterlab` | `.venv-core/bin/python -m pip install -e ".[core]"` |
| `data` | APIs, scraping & profiling helpers | `.venv-core/bin/python -m pip install -e ".[core,data]"` |
| `ml` | `scikit-learn`, `xgboost`, `lightgbm` | `.venv-core/bin/python -m pip install -e ".[core,ml]"` |
| `web` | `dash`, `flask`, `fastapi`, `uvicorn` | `.venv-core/bin/python -m pip install -e ".[core,web]"` |
| `all` | Full stack (`core,data,ml,web,dev`) | `.venv-core/bin/python -m pip install -e ".[core,data,ml,web,dev]"` |

*(On Windows, replace `.venv-core/bin/python` with
`.venv-core\Scripts\python.exe`.)*

---

### Step 3 — Verify Installation & Kernel Registration

Run these checks from the repository root to verify `.venv-core`:

```bash
# 1. Confirm isolated Python interpreter
.venv-core/bin/python -c "import sys; print(sys.executable)"

# 2. Confirm JupyterLab installation
.venv-core/bin/jupyter --version

# 3. Confirm registered Jupyter kernel (e.g., ds-core)
.venv-core/bin/jupyter kernelspec list
```

**Expected result:** All paths must resolve inside
`<repo-root>/.venv-core/...` rather than global system Python.

---

### Step 4 — Start Working in Notebooks (`src/paths.py` Anchoring)

1. Launch JupyterLab:
   ```bash
   .venv-core/bin/jupyter lab
   ```
2. Duplicate `notebooks/00_ProjectTemplate.ipynb` for each step
   (`S0.0_...`, `S1.0_...`).
3. Select the **`ds-core`** kernel in the top-right corner of the notebook.
4. Anchor Cell 0 to `src/paths.py` for OS-agnostic path resolution:
   ```python
   import sys
   from pathlib import Path

   root = (
       Path.cwd().resolve().parent
       if Path.cwd().name == "notebooks"
       else Path.cwd().resolve()
   )
   if str(root / "src") not in sys.path:
       sys.path.insert(0, str(root / "src"))

   from paths import setup_workspace
   PATHS = setup_workspace()
   ```

---

## 🧠 Part 2 — Using `contextknowledge/` for Differential Self-Learning

`contextknowledge/` converts any repository, branch, or subfolder into a
**priority-ordered Markdown mosaic** so a cloud LLM can compare code
and data patterns against your theory notes in `background/theory/*.md`.

```text
  INPUT SOURCE (Choose 1)          PARSER (iterador.py)       OUTPUT MOSAIC
┌─────────────────────────┐      ┌──────────────────────┐   ┌────────────────────┐
│ 1. owncontext/ or other/│      │ • Ignores .venv,     │   │ context<Repo>_<Br>/│
│ 2. Local path (--source)│─────►│   node_modules, cache│──►│ 00_MASTER_CONTEXT  │
│ 3. GitHub URL (--source)│      │ • Samples DB/CSV/JSON│   │ 01..05 Priority    │
└─────────────────────────┘      │ • AST-parses long .py│   │    Shards (.md)    │
                                 └──────────────────────┘   └────────────────────┘
```

### Step 1 — Prepare Your Baseline & Profile

1. **`background/theory/*.md`:** Add your current theory notes here.
   Already-covered concepts are summarized in a table while missing
   concepts are developed in full.
2. **`contextknowledge/personalprofile.md`:** Keep your technical
   background and goals updated.
3. **`contextknowledge/systemprompt.md`:** Enforces a single, indexed
   **Master Theory Document** structured as:
   `Intuition` $\rightarrow$ `Step-by-Step Mathematical Example`
   $\rightarrow$ `Applied Python Code tied to the repo`.

---

### Step 2 — Choose an Ingestion Modality & Run `iterador.py`

#### Modality 1 — Default Context Folders (`owncontext/` or `othercontext/`)
Place a repo copy inside `contextknowledge/owncontext/` (audit own code)
or `contextknowledge/othercontext/` (learn from external repo) and run:
```bash
.venv-core/bin/python contextknowledge/iterador.py --mode own
.venv-core/bin/python contextknowledge/iterador.py --mode other
```

#### Modality 2 — Direct Local Path (`--source /path/to/project`)
Point directly to any local folder without copying files:
```bash
.venv-core/bin/python contextknowledge/iterador.py \
  --mode own \
  --source ~/Documents/MyProject \
  --ignore-dir docs,persisted
```

#### Modality 3 — Direct GitHub URL (`--source https://github.com/...`)
Pass a GitHub repo root, branch (`/tree/<branch>`), or subdirectory:
```bash
.venv-core/bin/python contextknowledge/iterador.py \
  --mode other \
  --source [https://github.com/](https://github.com/)<owner>/<repo>/tree/<branch>/<subdir> \
  --branch "<optional-branch-override>"
```

---

### CLI Reference Table

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--mode` | *(required)* | `own` (audit own code) or `other` (external repo). |
| `--source` | `None` | Local path or GitHub URL (`root`, `/tree/<branch>`, `/subdir`). |
| `--branch` | `None` | Explicit branch override for fetch and output naming. |
| `--bundle-mode` | `sharded` | `sharded` (`00` + `01..05` shards) or `single` (`00_FULL_BUNDLE`). |
| `--ignore-dir` | `[]` | Extra folder name(s) or relative path(s) to exclude. |
| `--csv-head` | `8` | Sample rows extracted per `.csv`/`.tsv` (up to 5 per DB table). |
| `--max-chars` | `18000` | Character cap per file before AST summary or truncation. |
| `--output-dir` | `context<Repo>_<Br>` | Custom destination folder inside `contextknowledge/`. |

---

### Step 3 — Synthesize & Close Knowledge Gaps

1. Open the generated folder `contextknowledge/context<Repo>_<Branch>/`.
2. Upload **`00_MASTER_CONTEXT.md`** along with the top-priority shards
   (**`01_notebooks.md`**, **`03_src_core.md`**, and **`02_data_schemas.md`**)
   to your cloud LLM.
3. Save the resulting **Master Theory Document** inside `background/theory/`
   so future runs automatically recognize those topics as covered.

---

## 🛠️ Quick Troubleshooting

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| `Permission denied: ./scripts/bootstrap_jupy.sh` | Missing executable bit on Linux/macOS. | Run `chmod +x scripts/*.sh` before executing. |
| `ExecutionPolicy` error on Windows `.ps1` | PowerShell blocks unsigned local scripts. | Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`. |
| `unrecognized arguments` on `--ignore-dir` | Space-separated folders instead of commas. | Use `--ignore-dir docs,persisted` or repeat `--ignore-dir`. |
| `[DUCKDB_READ_NOTE: No module named 'duckdb']` | Running with global Python instead of `.venv`. | Launch `iterador.py` with `.venv-core/bin/python`. |
| Notebook cannot import `paths` | Kernel started without `src/` in `sys.path`. | Run Cell 0 (`setup_workspace()`) and select `ds-core`. |
