# Data Science Workflows Template

Reusable, cross-platform project template for **Data Science, ML/analytics pipelines, interactive web apps (`Dash` / `Flask` / `FastAPI`), and structured self-learning (`contextknowledge/`)**.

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
│   ├── iterador.py             # Compact context & prompt generator
│   ├── personalprofile.md      # User background, habits, and career goals
│   ├── systemprompt.md         # Instructions for cloud AI gap analysis
│   ├── owncontext/             # Nested own repo/branch to audit or compare
│   └── othercontext/           # Nested external/reference repo to learn from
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


## 2. Using `contextknowledge/` for Self-Learning & Gap Analysis

`contextknowledge/` turns any repository or branch into a **compact Markdown context + differential theory prompt** for a cloud LLM, comparing what is in the target repository against what you already have documented in `background/theory/*.md`.

### How Each File Works

- **`contextknowledge/personalprofile.md`:** Describes your technical background, working style, current strengths, and career/learning goals so the AI calibrates depth and explanations.
    
- **`background/theory/*.md`:** Your reference theory library. The AI uses these Markdown files as your baseline of what you already know or have formalized.
    
- **`contextknowledge/owncontext/`:** Place a copy or branch of **your own** repository here to audit implicit assumptions, detect blind spots, or identify theory you applied in code without yet documenting in `background/theory/`.
    
- **`contextknowledge/othercontext/`:** Place an **external or reference** repository here to learn new techniques, patterns, and mathematical/engineering concepts through differential comparison.
    
- **`contextknowledge/systemprompt.md`:** Defines the **Context, Role, Objectives, and Constraints** so the cloud AI inventories concepts, classifies gaps (`Covered`, `Partially Covered`, `Missing / Required`), prioritizes a learning sequence, and drafts theory notes for `background/theory/`.
    
- **`contextknowledge/iterador.py`:** Iterates over iterable text/data files in `owncontext` or `othercontext`, formatting entries as `<path>:{"<content>"}` while applying smart sampling:
    
    - **Tabular files (`.csv`, `.tsv`, `.duckdb`, `.sqlite`/`.db`):** Extracts columns/schema and a small `head` sample instead of dumping full datasets.
        
    - **Dictionaries / structured configs (`.json`, etc.):** Preserves nested key structures with sampled list items (`head`-style).
        
    - **Notebooks (`.ipynb`):** Extracts cell types and source code/markdown cleanly without heavy image/output bloat.
        
    - **Code & text files (`.py`, `.md`, `.sql`, `.sh`, `.ps1`, etc.):** Includes file contents up to a configurable character cap while skipping build/environment/cache folders.
        

### Step-by-Step Workflow

1. **Add your baseline theory** as `*.md` files under `background/theory/`.
    
2. **Update `contextknowledge/personalprofile.md`** if your focus or learning goals shift.
    
3. **Drop the target repository** into either:
    
    - `contextknowledge/owncontext/<repo-or-branch>/` (for your own code), or
        
    - `contextknowledge/othercontext/<repo-or-branch>/` (for an external repo).
        
4. **Generate the compact context bundle** using `iterador.py`:

```bash
# Compare against a repository inside contextknowledge/owncontext/
.venv-core/bin/python contextknowledge/iterador.py --mode own

# Compare against a repository inside contextknowledge/othercontext/
.venv-core/bin/python contextknowledge/iterador.py --mode other
```

Optional flags:

- `--csv-head 8` — number of sample rows for tables/CSVs.
    
- `--max-chars 15000` — max characters per individual file/notebook.
    
- `--output path/to/bundle.md` — custom output path (defaults to `contextknowledge/context_bundle_<mode>.md`).

 5. **Feed the generated Markdown bundle** (`contextknowledge/context_bundle_own.md` or `context_bundle_other.md`) to your cloud AI assistant to get the missing theory roadmap and draft new notes into `background/theory/`
