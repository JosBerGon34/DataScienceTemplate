## Repository Structure

```markdown
# Data Science Workflows Template
Reusable, cross-platform project template for **Data Science, ML/analytics pipelines, interactive web apps (`Dash` / `Flask` / `FastAPI`), and structured self-learning (`contextknowledge/`)**.
## Repository Structure
<repo-root>/
├── background/
│   ├── Sheets/                 # Cheat sheets and quick references
│   ├── manuals/                # Operational and environment manuals
│   └── theory/                 # Reference theory notes (*.md) used as baseline
├── contextknowledge/
│   ├── iterador.py             # Compact context & Master Theory prompt generator
│   ├── personalprofile.md      # User background, habits, and career goals
│   ├── systemprompt.md         # Instructions for indexed differential theory synthesis
│   ├── owncontext/             # Default folder for own repo/branch to audit
│   └── othercontext/           # Default folder for external/reference repo to learn from
├── docs/                       # Documentation (GitHub Pages compatible)
├── notebooks/                  # Step notebooks (starting from 00_ProjectTemplate.ipynb)
├── persisted/
│   ├── dictionaries/           # Saved mappings and schemas
│   ├── framework/              # Reusable framework artifacts
│   └── models/                 # Serialized model bundles (*.joblib)
├── scripts/
│   ├── bootstrap_jupy.sh       # Host/environment bootstrap (Linux & Git Bash)
│   ├── bootstrap_jupy.ps1      # Host/environment bootstrap (Windows PowerShell)
│   ├── venv_kernel_setup.sh    # Creates .venv-core, installs extras & registers kernel
│   └── venv_kernel_setup.ps1   # Creates .venv-core, installs extras & registers kernel (PS)
├── src/
│   ├── __init__.py
│   ├── paths.py                # Dynamic ROOT_DIR anchoring & folder setup
│   ├── steps/                  # Pipeline modules
│   ├── apps_dash/              # Plotly Dash app sandbox
│   ├── apps_flask/             # Flask API/web sandbox
│   └── apps_fapi/              # FastAPI service sandbox
├── temp/                       # Temporary staging files & local DBs (gitignored)
├── web/                        # Static/web assets
├── .gitignore
└── pyproject.toml              # Dependencies grouped by workflow extras

```




## 1. Installing the Environment From Scratch

### Prerequisites

- **Git** installed and configured (`user.name` and `user.email`).
    
- **Python 3.13** (recommended) available in `PATH` (or via the `py` launcher on Windows).
    
- **Chromium** (or Chrome/Edge) installed on the host machine if you want a graphical browser client for JupyterLab.
    
- On **Windows 11**, you can run `.sh` scripts from **Git Bash** or `.ps1` scripts from **PowerShell**.
    

### Step 1 — Clone & Initialize Local Git

If you are starting from a new local template folder:

```bash
git clone <YOUR_REPO_URL>
cd <repo-folder>
```

If you are working on a fresh local template repository:

```bash
git init
git branch -M main
```

### Step 2 — Bootstrap Host Environment & Virtual Environment + Kernel

1. **Run host bootstrap** (`bootstrap_jupy.sh` on Linux/Git Bash, or `bootstrap_jupy.ps1` on Windows PowerShell):

```bash
chmod +x scripts/bootstrap_jupy.sh scripts/venv_kernel_setup.sh
./scripts/bootstrap_jupy.sh
```
(On Windows PowerShell: `.\scripts\bootstrap_jupy.ps1`)

  2. Create `.venv-core`, install `pyproject.toml` extras, and register the Jupyter kernel:

```bash
./scripts/venv_kernel_setup.sh core
```

_(On Windows PowerShell: `.\scripts\venv_kernel_setup.ps1 -Extras "core"`)_

You can combine optional dependency blocks defined in `pyproject.toml` (for example `core,data,ml,web,dev`):

```bash
.venv-core/bin/python -m pip install -e ".[core,data,ml,dev]"
```


### Step 3 — Verify Installation

Check that Python, JupyterLab, and the registered kernel point to `.venv-core`:

```bash
.venv-core/bin/python -c "import sys; print(sys.executable)"
.venv-core/bin/jupyter --version
.venv-core/bin/jupyter kernelspec list
```

When opening notebooks in `notebooks/`, select your registered kernel (e.g., `ds-core`) and anchor paths using `src/paths.py`.


## 2. Using `contextknowledge/` for Self-Learning & Differential Theory

`contextknowledge/` converts any repository, branch, or subfolder into a **compact Markdown context + indexed Master Theory prompt** for a cloud LLM, comparing the code and data patterns in the target source against your existing notes in `background/theory/*.md`.

### Core Components

- **`contextknowledge/personalprofile.md`:** Captures your technical background, working environment, and learning goals so the AI calibrates depth and pedagogy.
    
- **`background/theory/*.md`:** Your baseline theory library. The AI cross-checks target concepts against these files so already-covered theory is summarized in a table while missing theory is developed in full.
    
- **`contextknowledge/systemprompt.md`:** Instructs the LLM to output **one single, indexed Master Study Document** in English (high-school to 1st-year university level), structured around **Intuition $\rightarrow$ Step-by-Step Math Example $\rightarrow$ Applied Python Code tied to the repository**.
    
- **`contextknowledge/iterador.py`:** Scans only project-relevant files (ignoring virtual environments, `node_modules`, caches, lockfiles, images, and binary artifacts), ranks them by architectural priority, and formats clean fenced Markdown blocks (`### File: \`<rel_path>``) using smart extraction:
    
    1. **Priority 1 — Notebooks (`.ipynb`):** Extracts Markdown and code cells cleanly without heavy base64 outputs.
        
    2. **Priority 2 — Relational DBs, Tables & Dictionaries (`.duckdb`, `.sqlite`/`.db`, `.csv`, `.tsv`, `.json`, `.toml`):** Extracts table schemas and a compact `head` sample for tabular stores, and preserves nested key structures while sampling long lists and large key maps (`head`-style).
        
    3. **Priority 3 — Core Pipeline & Wrapper Modules (`src/**/*.py`):** Preserves full modules or automatically extracts AST signatures, constants, and docstrings when a file exceeds `--max-chars`.
        
    4. **Priority 4 — Web Deployments (`apps_dash`, `apps_flask`, `apps_fapi`, `frontend/`):** Captures backend services and frontend components while excluding `node_modules` and static binary assets.
        

### Three Ingestion Modalities (`--source`)

`iterador.py` supports three ways to feed the target repository without manually copying files:

1. **Default Context Folders (`owncontext/` or `othercontext/`):** Omit `--source` to read directly from `contextknowledge/owncontext/` (for auditing your own code) or `contextknowledge/othercontext/` (for learning from an external repository).
    
2. **Direct Local Path (`--source /path/to/repo`):** Point directly to any local directory or project subfolder on disk.
    
3. **Direct GitHub URL (`--source https://github.com/...`):** Pass a GitHub repository root, a specific branch (`/tree/<branch>`), or a deep subfolder URL (`/tree/<branch>/<subdir>`). `iterador.py` downloads a lightweight archive into a temporary directory (with shallow `git clone --depth 1` fallback), builds the bundle, and cleans up automatically.

### CLI Usage & Options

Run `iterador.py` using `.venv-core/bin/python` (so optional drivers like `duckdb` are available when inspecting `.duckdb` files):


```bash
# Modality 1: Default folders (contextknowledge/owncontext or othercontext)
.venv-core/bin/python contextknowledge/iterador.py --mode own
.venv-core/bin/python contextknowledge/iterador.py --mode other

# Modality 2: Direct local path (no manual copy needed)
.venv-core/bin/python contextknowledge/iterador.py --mode own --source ~/Documents/MyProject

# Modality 3: GitHub URL (repo root, branch, or specific subdirectory)
.venv-core/bin/python contextknowledge/iterador.py --mode other --source [https://github.com/](https://github.com/)<owner>/<repo>/tree/<branch>/<subdir>

```

#### Available CLI Flags

|**Flag**|**Default**|**Description**|
|---|---|---|
|`--mode`|_(required)_|`own` / `owncontext` (audit own code) or `other` / `othercontext` (learn from external repo).|
|`--source`|`None`|Optional local folder path or GitHub URL (`root`, `/tree/<branch>`, or `/tree/<branch>/<subdir>`).|
|`--ignore-dir`|`[]`|Extra directory name(s) or relative path(s) to exclude. Supports comma-separated values or repeated flags (e.g., `--ignore-dir temp,persisted --ignore-dir src/legacy`).|
|`--csv-head`|`8`|Number of sample rows extracted for `.csv`/`.tsv` files (and up to 5 rows per table in `.duckdb`/`.sqlite`).|
|`--max-chars`|`18000`|Character budget per file before switching to structural AST summarization (for `.py`) or truncation.|
|`--output`|`contextknowledge/context_bundle_<mode>.md`|Custom destination path for the generated Markdown bundle.|
|`--root`|`<repo-root>`|Override repository root containing `contextknowledge/` and `background/theory/`.|

### Recommended Workflow

1. Keep your current theory notes up to date under `background/theory/*.md` and refine `contextknowledge/personalprofile.md` when your focus changes.
    
2. Run `iterador.py` with the desired modality and `--ignore-dir` filters to generate `contextknowledge/context_bundle_own.md` or `context_bundle_other.md`.
    
3. Upload or paste the generated bundle into your cloud LLM to obtain the **Master Theory Document**, then save the resulting Markdown notes into `background/theory/` so future runs automatically recognize those topics as covered.

