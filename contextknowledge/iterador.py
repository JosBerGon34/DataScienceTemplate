#!/usr/bin/env python3
"""Project-focused compact context & sharded mosaic builder for owncontext / othercontext / local path / GitHub URL."""

from __future__ import annotations

import argparse
import ast
import csv
import json
import re
import shutil
import sqlite3
import subprocess
import tempfile
import tomllib
import urllib.request
import zipfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

IGNORED_DIRS = {
    ".git",
    ".github",
    ".vscode",
    ".idea",
    ".venv",
    ".venv-core",
    "venv",
    "env",
    "conda",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".ipynb_checkpoints",
    "node_modules",
    ".pw-browsers",
    "dist",
    "build",
    ".next",
    ".cache",
    "site-packages",
    "lib",
    "lib64",
    "include",
    "share",
    "bin",
    "scripts",
    "__macosx",
    ".virtual_documents",
}

IGNORED_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".ico",
    ".webp",
    ".pdf",
    ".joblib",
    ".pkl",
    ".pickle",
    ".sav",
    ".parquet",
    ".wal",
    ".pyc",
    ".pyo",
    ".so",
    ".dll",
    ".exe",
    ".bin",
    ".log",
    ".pid",
    ".lock",
    ".whl",
    ".zip",
    ".gz",
    ".tar",
}

SUPPORT_FILENAMES = {
    "requirements.txt",
    "requirements-dev.txt",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "dockerfile",
    ".dockerignore",
    ".gitignore",
    ".gitattributes",
    ".env",
    ".env.example",
    ".env.local",
    "makefile",
    "poetry.lock",
    "uv.lock",
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    ".jupyter.pid",
}

SUPPORT_PREFIXES = (
    "bootstrap_",
    "venv_kernel_setup",
    "setup_venv",
    "run.sh",
    "stop.sh",
    "clean.sh",
    "update.sh",
)

DB_EXTS = {".duckdb", ".sqlite", ".sqlite3", ".db"}
CSV_EXTS = {".csv", ".tsv"}
DICT_EXTS = {".json", ".toml"}
PROJECT_CODE_EXTS = {".py", ".sql", ".ts", ".tsx", ".js", ".jsx", ".yaml", ".yml"}

EXT_TO_LANG = {
    ".py": "python",
    ".ipynb": "markdown",
    ".json": "json",
    ".toml": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".sql": "sql",
    ".sh": "bash",
    ".ts": "typescript",
    ".tsx": "tsx",
    ".js": "javascript",
    ".jsx": "jsx",
    ".md": "markdown",
    ".csv": "json",
    ".tsv": "json",
    ".duckdb": "text",
    ".sqlite": "text",
    ".sqlite3": "text",
    ".db": "text",
}

SHARD_SPECS: dict[int, tuple[str, str]] = {
    1: ("01_notebooks.md", "Notebooks (`*.ipynb`)"),
    2: ("02_data_schemas.md", "Databases, Tables & Dictionaries (`*.duckdb`, `*.sqlite`, `*.csv`, `*.json`, `*.toml`)"),
    3: ("03_src_core.md", "Core Pipeline Modules, Wrappers & Functions (`src/**/*.py`)"),
    4: ("04_web_deploys.md", "Web Deployments & Frontends (`apps_dash`, `apps_flask`, `apps_fapi`, `frontend/`)"),
    5: ("05_other_files.md", "Other Relevant Project Files"),
}

GITHUB_URL_RE = re.compile(
    r"^https?://(?:www\.)?github\.com/"
    r"(?P<owner>[^/]+)/(?P<repo>[^/#?]+?)(?:\.git)?"
    r"(?:/tree/(?P<branch>[^/]+)(?:/(?P<subpath>.*))?)?/?$"
)


def _sanitize_slug(raw: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", raw.strip()).strip("._-")


def _parse_github_url(url: str) -> tuple[str, str, str | None, str]:
    match = GITHUB_URL_RE.match(url.strip())
    if not match:
        raise ValueError(f"Invalid or unsupported GitHub URL: {url}")
    owner = match.group("owner")
    repo = match.group("repo")
    branch = match.group("branch")
    subpath = (match.group("subpath") or "").strip("/")
    return owner, repo, branch, subpath


def _detect_local_git_branch(path: Path) -> str | None:
    try:
        res = subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
        branch = res.stdout.strip()
        return branch if branch and branch != "HEAD" else None
    except Exception:
        return None


def _fetch_github_to_dir(url: str, staging_dir: Path, explicit_branch: str | None = None) -> tuple[Path, str | None]:
    owner, repo, url_branch, subpath = _parse_github_url(url)
    effective_branch = (explicit_branch or "").strip() or url_branch
    candidate_branches = [effective_branch] if effective_branch else ["main", "master"]

    for br in candidate_branches:
        zip_url = f"https://codeload.github.com/{owner}/{repo}/zip/refs/heads/{br}"
        zip_path = staging_dir / f"{repo}-{_sanitize_slug(br)}.zip"
        try:
            req = urllib.request.Request(zip_url, headers={"User-Agent": "ContextBundle-Iterator/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp, open(zip_path, "wb") as out:
                shutil.copyfileobj(resp, out)
            with zipfile.ZipFile(zip_path, "r") as zf:
                zf.extractall(staging_dir)

            dirs = [d for d in staging_dir.iterdir() if d.is_dir()]
            if not dirs:
                raise FileNotFoundError("Extracted ZIP archive contained no directories.")
            extracted_root = dirs[0]

            target = extracted_root / subpath if subpath else extracted_root
            if not target.exists():
                raise FileNotFoundError(f"Subpath '{subpath}' not found in {owner}/{repo}@{br}")
            return target, br
        except Exception:
            if zip_path.exists():
                zip_path.unlink()
            if effective_branch:
                break

    # Fallback: shallow git clone (handles custom default branches or SSH/credential helpers)
    clone_dir = staging_dir / repo
    cmd = ["git", "clone", "--depth", "1"]
    if effective_branch:
        cmd.extend(["--branch", effective_branch])
    cmd.extend([f"https://github.com/{owner}/{repo}.git", str(clone_dir)])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)

    detected_br = effective_branch or _detect_local_git_branch(clone_dir)
    target = clone_dir / subpath if subpath else clone_dir
    if not target.exists():
        raise FileNotFoundError(f"Subpath '{subpath}' not found after cloning {url}")
    return target, detected_br


def _derive_target_slug(
    source: str | None,
    default_dir: Path,
    resolved_branch: str | None = None,
) -> str:
    """Builds 'context<FolderName>' or 'context<FolderName>_<Branch>'."""
    if not source:
        subdirs = [d.name for d in default_dir.iterdir() if d.is_dir() and not d.name.startswith(".")] if default_dir.exists() else []
        raw_name = subdirs[0] if len(subdirs) == 1 else default_dir.name
    elif source.strip().startswith(("http://", "https://")):
        _, repo, _, subpath = _parse_github_url(source.strip())
        raw_name = Path(subpath).name if subpath else repo
    else:
        raw_name = Path(source.strip()).expanduser().resolve().name

    base_slug = _sanitize_slug(raw_name) or "project"
    branch_slug = _sanitize_slug(resolved_branch) if resolved_branch else ""
    return f"context{base_slug}_{branch_slug}" if branch_slug else f"context{base_slug}"


@contextmanager
def resolve_target_source(
    source: str | None,
    default_dir: Path,
    branch: str | None = None,
) -> Iterator[tuple[Path, str, str, str | None]]:
    """
    Resolves --source and --branch from:
      1) None -> default local folder (owncontext / othercontext)
      2) Local filesystem path (auto-detects active git branch if --branch not given)
      3) GitHub URL (uses --branch if provided, else URL branch, else default repo branch)
    Yields (resolved_path, display_label, context_folder_name, resolved_branch).
    """
    explicit_branch = (branch or "").strip() or None

    if not source:
        detected_br = explicit_branch or (_detect_local_git_branch(default_dir) if default_dir.exists() else None)
        folder_slug = _derive_target_slug(None, default_dir, resolved_branch=detected_br)
        yield default_dir, default_dir.name, folder_slug, detected_br
        return

    cleaned = source.strip()
    if cleaned.startswith(("http://", "https://")):
        with tempfile.TemporaryDirectory(prefix="ck_gh_") as tmp:
            resolved, resolved_br = _fetch_github_to_dir(cleaned, Path(tmp), explicit_branch=explicit_branch)
            folder_slug = _derive_target_slug(cleaned, default_dir, resolved_branch=resolved_br)
            label = f"{cleaned} (branch: {resolved_br})" if resolved_br else cleaned
            yield resolved, label, folder_slug, resolved_br
        return

    local_path = Path(cleaned).expanduser().resolve()
    if not local_path.exists():
        raise FileNotFoundError(f"Local source path does not exist: {local_path}")
    resolved_br = explicit_branch or _detect_local_git_branch(local_path)
    folder_slug = _derive_target_slug(cleaned, default_dir, resolved_branch=resolved_br)
    label = f"{local_path} (branch: {resolved_br})" if resolved_br else str(local_path)
    yield local_path, label, folder_slug, resolved_br


def _parse_extra_ignored(raw_ignore_dirs: list[str] | None) -> tuple[set[str], set[str]]:
    names: set[str] = set()
    rel_paths: set[str] = set()
    for raw in raw_ignore_dirs or []:
        for token in raw.split(","):
            cleaned = token.strip().strip("/\\").replace("\\", "/")
            if not cleaned:
                continue
            if "/" in cleaned:
                rel_paths.add(cleaned.lower())
            else:
                names.add(cleaned.lower())
    return names, rel_paths


def _is_ignored_path(
    path: Path,
    root: Path,
    extra_names: set[str] | None = None,
    extra_paths: set[str] | None = None,
) -> bool:
    rel_parts = path.relative_to(root).parts
    rel_parts_low = [p.lower() for p in rel_parts]
    rel_posix_low = path.relative_to(root).as_posix().lower()

    if any(
        part in IGNORED_DIRS
        or part.startswith(".venv")
        or part.endswith(".egg-info")
        for part in rel_parts_low[:-1]
    ):
        return True

    if extra_names and any(part in extra_names for part in rel_parts_low[:-1]):
        return True

    if extra_paths and any(
        rel_posix_low == ep or rel_posix_low.startswith(ep + "/")
        for ep in extra_paths
    ):
        return True

    name_low = path.name.lower()
    if name_low in SUPPORT_FILENAMES or path.suffix.lower() in IGNORED_SUFFIXES:
        return True
    if name_low.startswith(SUPPORT_PREFIXES):
        return True

    if len(rel_parts) == 2 and rel_parts_low[0] == "scripts":
        return True

    if name_low == "iterador.py" or (
        name_low.startswith(("context_bundle_", "00_master_context")) and name_low.endswith(".md")
    ):
        return True

    return False


def _priority_rank(rel_posix: str) -> tuple[int, str]:
    low = rel_posix.lower()
    suffix = Path(low).suffix

    if suffix == ".ipynb":
        return (1, low)
    if suffix in DB_EXTS or suffix in CSV_EXTS or suffix in DICT_EXTS:
        return (2, low)
    if any(
        k in low
        for k in ("apps_dash", "apps_flask", "apps_fapi", "/app/", "frontend/", "dashboard", "api/")
    ):
        return (4, low)
    if low.startswith("src/") and any(
        k in low for k in ("pipeline", "wrapper", "step", "path", "db", "artifact", "service", "model")
    ):
        return (3, low)
    if low.startswith("src/"):
        return (3, low)
    return (5, low)


def _sample_nested_dict(
    obj: Any,
    max_list_items: int = 3,
    max_dict_keys: int = 12,
    depth: int = 0,
    max_depth: int = 5,
) -> Any:
    if depth >= max_depth:
        return "<max_depth_reached>"
    if isinstance(obj, dict):
        keys = list(obj.keys())
        sampled = {
            str(k): _sample_nested_dict(
                obj[k],
                max_list_items=max_list_items,
                max_dict_keys=max_dict_keys,
                depth=depth + 1,
                max_depth=max_depth,
            )
            for k in keys[:max_dict_keys]
        }
        if len(keys) > max_dict_keys:
            extra = keys[max_dict_keys:]
            sampled["__truncated_keys__"] = f"+{len(extra)} more keys (e.g. {extra[:5]})"
        return sampled
    if isinstance(obj, list):
        if len(obj) <= max_list_items:
            return [
                _sample_nested_dict(
                    item,
                    max_list_items=max_list_items,
                    max_dict_keys=max_dict_keys,
                    depth=depth + 1,
                    max_depth=max_depth,
                )
                for item in obj
            ]
        sampled_list = [
            _sample_nested_dict(
                item,
                max_list_items=max_list_items,
                max_dict_keys=max_dict_keys,
                depth=depth + 1,
                max_depth=max_depth,
            )
            for item in obj[:max_list_items]
        ]
        sampled_list.append(f"<... {len(obj) - max_list_items} more items sampled (head-like) ...>")
        return sampled_list
    if isinstance(obj, str) and len(obj) > 300:
        return obj[:300] + "... [TRUNCATED_STR]"
    return obj


def _format_csv_head(path: Path, head_rows: int = 8) -> str:
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.reader(f, delimiter=delimiter)
        rows = []
        for _ in range(head_rows + 1):
            try:
                rows.append(next(reader))
            except StopIteration:
                break
    if not rows:
        return "[EMPTY_TABULAR_FILE]"
    header = rows[0]
    body = rows[1:]
    lines = [
        f"[TABULAR_HEAD | cols={len(header)} | columns={json.dumps(header, ensure_ascii=False)}]",
    ]
    for row in body:
        lines.append(json.dumps(dict(zip(header, row)), ensure_ascii=False))
    return "\n".join(lines)


def _format_db_head(path: Path, head_rows: int = 5) -> str:
    ext = path.suffix.lower()
    lines = [f"[RELATIONAL_DB_HEAD | file={path.name}]"]

    if ext == ".duckdb":
        try:
            import duckdb  # type: ignore

            con = duckdb.connect(str(path), read_only=True)
            try:
                tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
                for tbl in tables:
                    cols = [f"{r[0]} ({r[1]})" for r in con.execute(f'DESCRIBE "{tbl}"').fetchall()]
                    df_head = con.execute(f'SELECT * FROM "{tbl}" LIMIT {head_rows}').fetchdf()
                    lines.append(f"Table '{tbl}' | cols: {', '.join(cols)}")
                    lines.append(f"head: {df_head.to_dict(orient='records')}")
            finally:
                con.close()
            return "\n".join(lines)
        except Exception as exc:
            lines.append(f"[DUCKDB_READ_NOTE: {exc}]")
            return "\n".join(lines)

    if ext in {".sqlite", ".sqlite3", ".db"}:
        try:
            con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
            try:
                cur = con.cursor()
                tables = [
                    r[0]
                    for r in cur.execute(
                        "SELECT name FROM sqlite_master WHERE type IN ('table', 'view') ORDER BY name"
                    ).fetchall()
                ]
                for tbl in tables:
                    cols = [f"{r[1]} ({r[2]})" for r in cur.execute(f'PRAGMA table_info("{tbl}")').fetchall()]
                    col_names = [c.split(" (")[0] for c in cols]
                    rows = cur.execute(f'SELECT * FROM "{tbl}" LIMIT {head_rows}').fetchall()
                    lines.append(f"Table '{tbl}' | cols: {', '.join(cols)}")
                    lines.append(f"head: {[dict(zip(col_names, r)) for r in rows]}")
            finally:
                con.close()
            return "\n".join(lines)
        except Exception as exc:
            lines.append(f"[SQLITE_READ_NOTE: {exc}]")
            return "\n".join(lines)

    return "\n".join(lines)


def _format_notebook(path: Path, max_chars: int = 18000) -> str:
    raw = path.read_text(encoding="utf-8", errors="replace").strip()
    if not raw:
        return "[EMPTY_NOTEBOOK_FILE]"
    try:
        nb = json.loads(raw)
    except json.JSONDecodeError as exc:
        return f"[INVALID_NOTEBOOK_JSON: {exc}]"

    chunks: list[str] = []
    for i, cell in enumerate(nb.get("cells", [])):
        ctype = cell.get("cell_type", "unknown")
        src = "".join(cell.get("source", []))
        chunks.append(f"--- Cell {i} [{ctype}] ---\n{src}")
    text = "\n\n".join(chunks)
    return text[:max_chars] + "\n... [TRUNCATED NOTEBOOK] ..." if len(text) > max_chars else text


def _summarize_large_python(raw: str, max_chars: int) -> str:
    if len(raw) <= max_chars:
        return raw
    try:
        tree = ast.parse(raw)
        lines = raw.splitlines()
        out: list[str] = []
        for node in tree.body:
            start = node.lineno - 1
            end = getattr(node, "end_lineno", node.lineno)
            if isinstance(node, (ast.Import, ast.ImportFrom, ast.Assign, ast.AnnAssign)):
                out.extend(lines[start:end])
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                doc = ast.get_docstring(node)
                header_end = node.body[0].lineno - 1 if node.body else end
                out.extend(lines[start:header_end])
                if doc:
                    out.append(f'    """{doc}"""')
                if isinstance(node, ast.ClassDef):
                    for item in node.body:
                        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            m_start = item.lineno - 1
                            m_hdr = item.body[0].lineno - 1 if item.body else getattr(item, "end_lineno", item.lineno)
                            out.extend(lines[m_start:m_hdr])
                            out.append("        ...")
                else:
                    out.append(f"    # ... [body omitted: {end - header_end} lines] ...")
                out.append("")
        compact = "\n".join(out)
        return compact[:max_chars] + "\n# ... [AST SUMMARY TRUNCATED] ..." if len(compact) > max_chars else compact
    except SyntaxError:
        return raw[:max_chars] + "\n# ... [TRUNCATED FILE] ..."


def _extract_project_file(path: Path, csv_head: int = 8, max_chars: int = 18000) -> str | None:
    suffix = path.suffix.lower()

    if suffix == ".ipynb":
        return _format_notebook(path, max_chars=max_chars)
    if suffix in CSV_EXTS:
        return _format_csv_head(path, head_rows=csv_head)
    if suffix in DB_EXTS:
        return _format_db_head(path, head_rows=min(csv_head, 5))
    if suffix == ".py":
        raw = path.read_text(encoding="utf-8", errors="replace")
        return _summarize_large_python(raw, max_chars=max_chars)
    if suffix in DICT_EXTS:
        raw = path.read_text(encoding="utf-8", errors="replace")
        try:
            parsed = tomllib.loads(raw) if suffix == ".toml" else json.loads(raw)
            sampled = _sample_nested_dict(parsed, max_list_items=3, max_dict_keys=12)
            rendered = json.dumps(sampled, indent=1, ensure_ascii=False)
            return rendered[:max_chars] + "\n... [TRUNCATED DICT] ..." if len(rendered) > max_chars else rendered
        except Exception:
            return raw[:max_chars] + "\n... [TRUNCATED STRUCTURED FILE] ..." if len(raw) > max_chars else raw

    if suffix in PROJECT_CODE_EXTS:
        raw = path.read_text(encoding="utf-8", errors="replace")
        return raw[:max_chars] + "\n... [TRUNCATED FILE] ..." if len(raw) > max_chars else raw

    return None


def collect_theory_markdowns(theory_dir: Path) -> str:
    if not theory_dir.exists():
        return "[NO background/theory DIRECTORY FOUND]"
    md_files = sorted(theory_dir.rglob("*.md"), key=lambda p: str(p).lower())
    if not md_files:
        return "[NO *.md THEORY FILES FOUND IN background/theory]"

    parts: list[str] = []
    for md_path in md_files:
        body = md_path.read_text(encoding="utf-8", errors="replace").strip()
        parts.append(f"### Theory File: `{md_path.name}`\n\n{body}")
    return "\n\n---\n\n".join(parts)


def generate_context_bundle(
    repo_root: Path,
    mode: str,
    source: str | None = None,
    branch: str | None = None,
    bundle_mode: str = "sharded",
    csv_head: int = 8,
    max_chars: int = 18000,
    ignore_dirs: list[str] | None = None,
    output_dir: Path | None = None,
) -> Path:
    normalized = mode.strip().lower()
    folder = "owncontext" if normalized in {"own", "owncontext"} else "othercontext"

    ck_dir = repo_root / "contextknowledge"
    default_target_dir = ck_dir / folder
    profile_path = ck_dir / "personalprofile.md"
    sysprompt_path = ck_dir / "systemprompt.md"
    theory_dir = repo_root / "background" / "theory"

    extra_names, extra_paths = _parse_extra_ignored(ignore_dirs)

    profile_txt = profile_path.read_text(encoding="utf-8", errors="replace").strip() if profile_path.exists() else ""
    sysprompt_txt = sysprompt_path.read_text(encoding="utf-8", errors="replace").strip() if sysprompt_path.exists() else ""
    theory_txt = collect_theory_markdowns(theory_dir)

    with resolve_target_source(source, default_target_dir, branch=branch) as (
        target_dir,
        source_label,
        context_folder_name,
        resolved_branch,
    ):
        if not target_dir.exists():
            raise FileNotFoundError(f"Target directory not found: {target_dir}")

        out_folder = output_dir or (ck_dir / context_folder_name)
        out_folder.mkdir(parents=True, exist_ok=True)

        candidates = [
            p
            for p in target_dir.rglob("*")
            if p.is_file() and not _is_ignored_path(p, target_dir, extra_names=extra_names, extra_paths=extra_paths)
        ]
        candidates.sort(key=lambda p: _priority_rank(p.relative_to(target_dir).as_posix()))

        grouped: dict[int, list[str]] = {rank: [] for rank in SHARD_SPECS}
        grouped_files: dict[int, list[str]] = {rank: [] for rank in SHARD_SPECS}

        for file_path in candidates:
            rel_posix = file_path.relative_to(target_dir).as_posix()
            rank, _ = _priority_rank(rel_posix)
            content = _extract_project_file(file_path, csv_head=csv_head, max_chars=max_chars)
            if content is None:
                continue
            lang = EXT_TO_LANG.get(file_path.suffix.lower(), "text")
            grouped[rank].append(f"### File: `{rel_posix}`\n```{lang}\n{content}\n```")
            grouped_files[rank].append(rel_posix)

        branch_tag = f" · branch `{resolved_branch}`" if resolved_branch else ""

        if bundle_mode == "single":
            all_blocks = [blk for rank in sorted(SHARD_SPECS) for blk in grouped[rank]]
            compact_dump = "\n\n".join(all_blocks) if all_blocks else "[NO_PROJECT_FILES_FOUND]"
            single_file = out_folder / "00_FULL_BUNDLE.md"
            single_content = "\n\n".join(
                [
                    f"# Project Context Bundle (`{out_folder.name}` · `{folder}`{branch_tag})",
                    "## 1. Personal Profile",
                    profile_txt,
                    "## 2. Reference Theory (`background/theory/*.md`)",
                    theory_txt,
                    f"## 3. Prioritized Project Files (`{source_label}`)",
                    compact_dump,
                    "## 4. System Prompt",
                    sysprompt_txt,
                    (
                        "## 5. Final Prompt Directive\n"
                        f"Using the profile above, compare `{source_label}` against `background/theory/*.md`. "
                        "Produce ONE single, indexed Master Theory Document in English (high-school to 1st-year university level) "
                        "covering all missing or under-formalized concepts, each structured with: (1) Intuition, "
                        "(2) Step-by-step Mathematical Example, and (3) Applied Python Code tied to the repository."
                    ),
                ]
            ) + "\n"
            single_file.write_text(single_content, encoding="utf-8")
            return single_file

        # Sharded mosaic mode (default): 00_MASTER_CONTEXT.md + 01..05 priority shards
        manifest_lines: list[str] = []
        for rank in sorted(SHARD_SPECS):
            shard_filename, shard_desc = SHARD_SPECS[rank]
            blocks = grouped[rank]
            shard_path = out_folder / shard_filename
            if not blocks:
                if shard_path.exists():
                    shard_path.unlink()
                continue

            shard_body = (
                f"# Shard `{shard_filename}` — Priority {rank}: {shard_desc}\n"
                f"**Source:** `{source_label}` | **Parent Node:** `00_MASTER_CONTEXT.md`\n\n"
                + "\n\n".join(blocks)
                + "\n"
            )
            shard_path.write_text(shard_body, encoding="utf-8")
            line_count = shard_body.count("\n")
            file_preview = ", ".join(f"`{f}`" for f in grouped_files[rank][:6])
            if len(grouped_files[rank]) > 6:
                file_preview += f", ... (+{len(grouped_files[rank]) - 6} more)"
            manifest_lines.append(
                f"1. **`{shard_filename}`** — {shard_desc} ({len(blocks)} files, ~{line_count} lines)\n"
                f"   - Key files: {file_preview}"
            )

        master_file = out_folder / "00_MASTER_CONTEXT.md"
        master_content = "\n\n".join(
            [
                f"# Master Context Node (`{out_folder.name}` · `{folder}`{branch_tag})",
                "## 1. Personal Profile",
                profile_txt,
                "## 2. Reference Theory (`background/theory/*.md`)",
                theory_txt,
                f"## 3. Priority-Ordered Context Shards (`{source_label}`)",
                "\n".join(manifest_lines) if manifest_lines else "[NO_PROJECT_FILES_FOUND]",
                "## 4. System Prompt",
                sysprompt_txt,
                (
                    "## 5. Final Prompt Directive\n"
                    f"Using this Master Node (`00_MASTER_CONTEXT.md`) and its priority-ordered shards (`01_notebooks.md` .. `05_other_files.md`), "
                    f"compare `{source_label}` against `background/theory/*.md`. Produce ONE single, indexed Master Theory Document "
                    "in English (high-school to 1st-year university level) covering all missing or under-formalized concepts, "
                    "each structured with: (1) Intuition, (2) Step-by-step Mathematical Example, and (3) Applied Python Code tied to the repository."
                ),
            ]
        ) + "\n"
        master_file.write_text(master_content, encoding="utf-8")
        return out_folder


def main() -> None:
    root_default = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generate priority-ordered context mosaic or single Markdown bundle.")
    parser.add_argument("--mode", choices=["own", "other", "owncontext", "othercontext"], required=True)
    parser.add_argument(
        "--source",
        type=str,
        default=None,
        help="Optional local folder path or GitHub URL (root, /tree/<branch>, or /tree/<branch>/<subdir>).",
    )
    parser.add_argument(
        "--branch",
        type=str,
        default=None,
        help="Optional branch name override (used for GitHub fetch and context<Repo>_<Branch> output folder).",
    )
    parser.add_argument(
        "--bundle-mode",
        choices=["sharded", "single"],
        default="sharded",
        help="Output as 'sharded' mosaic (00_MASTER_CONTEXT.md + 01..05 shards) or 'single' file.",
    )
    parser.add_argument("--root", type=Path, default=root_default)
    parser.add_argument("--csv-head", type=int, default=8)
    parser.add_argument("--max-chars", type=int, default=18000)
    parser.add_argument("--output-dir", type=Path, default=None, help="Optional custom output directory.")
    parser.add_argument(
        "--ignore-dir",
        action="append",
        default=[],
        help="Extra directory name(s) or relative path(s) to ignore (comma-separated or repeated).",
    )
    args = parser.parse_args()

    mode_key = "own" if args.mode in {"own", "owncontext"} else "other"
    result_path = generate_context_bundle(
        args.root.resolve(),
        mode_key,
        source=args.source,
        branch=args.branch,
        bundle_mode=args.bundle_mode,
        csv_head=args.csv_head,
        max_chars=args.max_chars,
        ignore_dirs=args.ignore_dir,
        output_dir=args.output_dir,
    )
    print(f"[OK] Context mosaic generated at: {result_path}")


if __name__ == "__main__":
    main()
