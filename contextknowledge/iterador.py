#!/usr/bin/env python3
"""Project-focused compact context & prompt builder for owncontext / othercontext."""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from pathlib import Path
from typing import Any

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
    "Scripts",
    "__MACOSX",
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
DICT_EXTS = {".json"}
PROJECT_CODE_EXTS = {".py", ".sql", ".ts", ".tsx", ".js", ".jsx"}


def _escape_braced_content(text: str) -> str:
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = normalized.replace("\\", "\\\\")
    return normalized.replace('"', '\\"')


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
        for part in rel_parts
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
    if name_low in SUPPORT_FILENAMES or name_low.endswith(
        (".log", ".pid", ".lock", ".whl", ".tar.gz", ".zip")
    ):
        return True
    if name_low.startswith(SUPPORT_PREFIXES):
        return True

    # Ignore top-level/root support scripts outside src/ and notebooks/
    if len(rel_parts) == 2 and rel_parts[0].lower() == "scripts":
        return True

    # Avoid self-including contextknowledge bundles or iterator script if nested
    if rel_posix_low in {"contextknowledge/iterador.py"} or (
        rel_posix_low.startswith("contextknowledge/context_bundle_")
        and rel_posix_low.endswith(".md")
    ):
        return True

    return False


def _priority_rank(rel_posix: str) -> tuple[int, str]:
    """
    1: notebooks (*.ipynb)
    2: databases & dictionaries/tables (*.duckdb, *.sqlite, *.csv, *.json)
    3: src wrappers, pipelines & core functions
    4: web deploys (apps_dash, apps_flask, apps_fapi, app/, frontend/)
    5: other project files
    """
    low = rel_posix.lower()
    suffix = Path(low).suffix

    if suffix == ".ipynb":
        return (1, low)
    if suffix in DB_EXTS or suffix in CSV_EXTS or suffix in DICT_EXTS:
        return (2, low)
    if low.startswith("src/") and any(
        k in low for k in ("pipeline", "wrapper", "step", "path", "db", "artifact", "service", "model")
    ):
        return (3, low)
    if any(
        k in low
        for k in ("apps_dash", "apps_flask", "apps_fapi", "/app/", "frontend/", "dashboard", "api/")
    ):
        return (4, low)
    if low.startswith("src/"):
        return (3, low)
    return (5, low)


def _sample_nested_dict(obj: Any, max_list_items: int = 3, depth: int = 0, max_depth: int = 6) -> Any:
    if depth >= max_depth:
        return "<max_depth_reached>"
    if isinstance(obj, dict):
        return {
            str(k): _sample_nested_dict(v, max_list_items=max_list_items, depth=depth + 1, max_depth=max_depth)
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        if len(obj) <= max_list_items:
            return [
                _sample_nested_dict(item, max_list_items=max_list_items, depth=depth + 1, max_depth=max_depth)
                for item in obj
            ]
        sampled = [
            _sample_nested_dict(item, max_list_items=max_list_items, depth=depth + 1, max_depth=max_depth)
            for item in obj[:max_list_items]
        ]
        sampled.append(f"<... {len(obj) - max_list_items} more items sampled (head-like) ...>")
        return sampled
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
    nb = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    chunks: list[str] = []
    for i, cell in enumerate(nb.get("cells", [])):
        ctype = cell.get("cell_type", "unknown")
        src = "".join(cell.get("source", []))
        chunks.append(f"--- Cell {i} [{ctype}] ---\n{src}")
    text = "\n\n".join(chunks)
    return text[:max_chars] + "\n... [TRUNCATED NOTEBOOK] ..." if len(text) > max_chars else text


def _extract_project_file(path: Path, csv_head: int = 8, max_chars: int = 15000) -> str | None:
    suffix = path.suffix.lower()

    if suffix == ".ipynb":
        return _format_notebook(path, max_chars=max_chars)
    if suffix in CSV_EXTS:
        return _format_csv_head(path, head_rows=csv_head)
    if suffix in DB_EXTS:
        return _format_db_head(path, head_rows=min(csv_head, 5))
    if suffix in DICT_EXTS:
        raw = path.read_text(encoding="utf-8", errors="replace")
        try:
            sampled = _sample_nested_dict(json.loads(raw), max_list_items=3)
            rendered = json.dumps(sampled, indent=2, ensure_ascii=False)
            return rendered[:max_chars] + "\n... [TRUNCATED DICT] ..." if len(rendered) > max_chars else rendered
        except Exception:
            return raw[:max_chars] + "\n... [TRUNCATED JSON] ..." if len(raw) > max_chars else raw

    if suffix in PROJECT_CODE_EXTS:
        raw = path.read_text(encoding="utf-8", errors="replace")
        return raw[:max_chars] + "\n... [TRUNCATED FILE] ..." if len(raw) > max_chars else raw

    return None


def iter_project_files_to_compact_md(
    target_dir: Path,
    csv_head: int = 8,
    max_chars: int = 15000,
    extra_names: set[str] | None = None,
    extra_paths: set[str] | None = None,
) -> str:
    if not target_dir.exists():
        return f"[TARGET_DIR_NOT_FOUND: {target_dir}]"

    candidates = [
        p
        for p in target_dir.rglob("*")
        if p.is_file() and not _is_ignored_path(p, target_dir, extra_names=extra_names, extra_paths=extra_paths)
    ]
    candidates.sort(key=lambda p: _priority_rank(p.relative_to(target_dir).as_posix()))

    entries: list[str] = []
    for file_path in candidates:
        content = _extract_project_file(file_path, csv_head=csv_head, max_chars=max_chars)
        if content is None:
            continue
        rel_posix = file_path.relative_to(target_dir).as_posix()
        escaped = _escape_braced_content(content)
        entries.append(f'{rel_posix}:{{"{escaped}"}}')

    return ",\n".join(entries) if entries else "[NO_PROJECT_FILES_FOUND]"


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


def build_bundle(
    repo_root: Path,
    mode: str,
    csv_head: int = 8,
    max_chars: int = 15000,
    ignore_dirs: list[str] | None = None,
) -> str:
    normalized = mode.strip().lower()
    folder = "owncontext" if normalized in {"own", "owncontext"} else "othercontext"

    ck_dir = repo_root / "contextknowledge"
    target_dir = ck_dir / folder
    profile_path = ck_dir / "personalprofile.md"
    sysprompt_path = ck_dir / "systemprompt.md"
    theory_dir = repo_root / "background" / "theory"

    extra_names, extra_paths = _parse_extra_ignored(ignore_dirs)

    profile_txt = profile_path.read_text(encoding="utf-8", errors="replace").strip() if profile_path.exists() else ""
    sysprompt_txt = sysprompt_path.read_text(encoding="utf-8", errors="replace").strip() if sysprompt_path.exists() else ""
    theory_txt = collect_theory_markdowns(theory_dir)
    compact_dump = iter_project_files_to_compact_md(
        target_dir,
        csv_head=csv_head,
        max_chars=max_chars,
        extra_names=extra_names,
        extra_paths=extra_paths,
    )

    return "\n\n".join(
        [
            f"# Project Context Bundle (`{folder}`)",
            "## 1. Personal Profile",
            profile_txt,
            "## 2. Reference Theory (`background/theory/*.md`)",
            theory_txt,
            f"## 3. Prioritized Project Files (`contextknowledge/{folder}`)",
            "```text\n" + compact_dump + "\n```",
            "## 4. System Prompt",
            sysprompt_txt,
            (
                "## 5. Final Prompt Directive\n"
                f"Using the profile above, compare `contextknowledge/{folder}` against `background/theory/*.md`. "
                "Produce ONE single, indexed Master Theory Document in English (high-school to 1st-year university level) "
                "covering all missing or under-formalized concepts, each structured with: (1) Intuition, "
                "(2) Step-by-step Mathematical Example, and (3) Applied Python Code tied to the repository."
            ),
        ]
    ) + "\n"


def main() -> None:
    root_default = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description="Generate compact project-only Markdown bundle.")
    parser.add_argument("--mode", choices=["own", "other", "owncontext", "othercontext"], required=True)
    parser.add_argument("--root", type=Path, default=root_default)
    parser.add_argument("--csv-head", type=int, default=8)
    parser.add_argument("--max-chars", type=int, default=15000)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument(
        "--ignore-dir",
        action="append",
        default=[],
        help="Extra directory name(s) or relative path(s) to ignore (comma-separated or repeated).",
    )
    args = parser.parse_args()

    mode_key = "own" if args.mode in {"own", "owncontext"} else "other"
    out_file = args.output or (args.root / "contextknowledge" / f"context_bundle_{mode_key}.md")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(
        build_bundle(
            args.root.resolve(),
            mode_key,
            csv_head=args.csv_head,
            max_chars=args.max_chars,
            ignore_dirs=args.ignore_dir,
        ),
        encoding="utf-8",
    )
    print(f"[OK] Bundle written to: {out_file}")


if __name__ == "__main__":
    main()
