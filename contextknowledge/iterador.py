#!/usr/bin/env python3
"""Compact context & prompt builder for owncontext / othercontext repositories."""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from pathlib import Path
from typing import Any

SKIP_DIRS = {
    ".git",
    ".venv",
    ".venv-core",
    "venv",
    "env",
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
}

TEXT_EXTENSIONS = {
    ".py",
    ".ipynb",
    ".md",
    ".markdown",
    ".txt",
    ".rst",
    ".sql",
    ".sh",
    ".bash",
    ".zsh",
    ".fish",
    ".ps1",
    ".bat",
    ".cmd",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".env.example",
    ".r",
    ".rmd",
    ".jl",
    ".scala",
    ".go",
    ".rs",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".html",
    ".css",
    ".dockerfile",
}

TABULAR_CSV_EXTS = {".csv", ".tsv"}
DB_EXTS = {".duckdb", ".sqlite", ".sqlite3", ".db"}
DICT_EXTS = {".json", ".yaml", ".yml", ".toml"}


def _escape_braced_content(text: str) -> str:
    """Escape double quotes and normalize line endings for <path>:{\"<content>\"} syntax."""
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")
    return normalized.replace('"', '\\"')


def _should_skip_path(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    return any(part in SKIP_DIRS or part.startswith(".venv") for part in rel_parts)


def _sample_nested_structure(obj: Any, max_list_items: int = 3, depth: int = 0, max_depth: int = 6) -> Any:
    """Keep full key structure while sampling long lists like a table head."""
    if depth >= max_depth:
        return "<max_depth_reached>"
    if isinstance(obj, dict):
        return {
            str(k): _sample_nested_structure(v, max_list_items=max_list_items, depth=depth + 1, max_depth=max_depth)
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        if len(obj) <= max_list_items:
            return [
                _sample_nested_structure(item, max_list_items=max_list_items, depth=depth + 1, max_depth=max_depth)
                for item in obj
            ]
        sampled = [
            _sample_nested_structure(item, max_list_items=max_list_items, depth=depth + 1, max_depth=max_depth)
            for item in obj[:max_list_items]
        ]
        sampled.append(f"<... {len(obj) - max_list_items} more items sampled like table head ...>")
        return sampled
    return obj


def _format_csv_sample(path: Path, head_rows: int = 8) -> str:
    delimiter = "\t" if path.suffix.lower() == ".tsv" else ","
    try:
        with path.open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.reader(f, delimiter=delimiter)
            rows = []
            for _ in range(head_rows + 1):
                try:
                    rows.append(next(reader))
                except StopIteration:
                    break
        if not rows:
            return "[EMPTY CSV/TSV]"
        header = rows[0]
        body = rows[1:]
        lines = [
            f"[TABULAR HEAD SAMPLE | columns ({len(header)}): {', '.join(header)}]",
            f"columns: {json.dumps(header, ensure_ascii=False)}",
            f"head({len(body)}):",
        ]
        for r in body:
            lines.append(json.dumps(dict(zip(header, r)), ensure_ascii=False))
        return "\n".join(lines)
    except Exception as exc:
        return f"[CSV_SAMPLE_ERROR: {exc}]"


def _format_db_sample(path: Path, head_rows: int = 5) -> str:
    """Inspect relational/analytical DB schema and small head sample without dumping full tables."""
    ext = path.suffix.lower()
    size_mb = path.stat().st_size / (1024 * 1024) if path.exists() else 0.0
    summary_lines = [f"[RELATIONAL_DB_SAMPLE | file={path.name} | size={size_mb:.2f} MB]"]

    if ext == ".duckdb":
        try:
            import duckdb  # type: ignore

            con = duckdb.connect(str(path), read_only=True)
            try:
                tables = [r[0] for r in con.execute("SHOW TABLES").fetchall()]
                for tbl in tables:
                    cols = [f"{r[0]} ({r[1]})" for r in con.execute(f'DESCRIBE "{tbl}"').fetchall()]
                    sample_df = con.execute(f'SELECT * FROM "{tbl}" LIMIT {head_rows}').fetchdf()
                    summary_lines.append(f"Table '{tbl}' | cols: {', '.join(cols)}")
                    summary_lines.append(f"head({len(sample_df)}): {sample_df.to_dict(orient='records')}")
            finally:
                con.close()
            return "\n".join(summary_lines)
        except Exception as exc:
            summary_lines.append(f"[DUCKDB_INSPECT_NOTE: {exc}]")
            return "\n".join(summary_lines)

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
                    rows = cur.execute(f'SELECT * FROM "{tbl}" LIMIT {head_rows}').fetchall()
                    col_names = [c.split(" (")[0] for c in cols]
                    records = [dict(zip(col_names, row)) for row in rows]
                    summary_lines.append(f"Table '{tbl}' | cols: {', '.join(cols)}")
                    summary_lines.append(f"head({len(records)}): {records}")
            finally:
                con.close()
            return "\n".join(summary_lines)
        except Exception as exc:
            summary_lines.append(f"[SQLITE_INSPECT_NOTE: {exc}]")
            return "\n".join(summary_lines)

    return "\n".join(summary_lines)


def _format_dict_or_config(path: Path, max_chars: int = 12000, max_list_items: int = 3) -> str:
    raw = path.read_text(encoding="utf-8", errors="replace")
    if path.suffix.lower() == ".json":
        try:
            parsed = json.loads(raw)
            sampled = _sample_nested_structure(parsed, max_list_items=max_list_items)
            rendered = json.dumps(sampled, indent=2, ensure_ascii=False)
            if len(rendered) > max_chars:
                return rendered[:max_chars] + "\n... [TRUNCATED DICT SAMPLE] ..."
            return rendered
        except Exception:
            pass

    if len(raw) > max_chars:
        return raw[:max_chars] + "\n... [TRUNCATED CONFIG/DICT] ..."
    return raw


def _format_notebook(path: Path, max_chars: int = 18000) -> str:
    try:
        nb = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        cells = nb.get("cells", [])
        parts: list[str] = []
        for idx, cell in enumerate(cells):
            ctype = cell.get("cell_type", "unknown")
            src = "".join(cell.get("source", []))
            parts.append(f"--- Cell {idx} [{ctype}] ---\n{src}")
        joined = "\n\n".join(parts)
        if len(joined) > max_chars:
            return joined[:max_chars] + "\n... [TRUNCATED NOTEBOOK] ..."
        return joined
    except Exception as exc:
        raw = path.read_text(encoding="utf-8", errors="replace")
        return f"[NOTEBOOK_PARSE_FALLBACK: {exc}]\n{raw[:max_chars]}"


def _extract_file_representation(path: Path, max_chars: int = 15000, csv_head: int = 8) -> str | None:
    suffix = path.suffix.lower()
    name_low = path.name.lower()

    if suffix in TABULAR_CSV_EXTS:
        return _format_csv_sample(path, head_rows=csv_head)

    if suffix in DB_EXTS:
        return _format_db_sample(path, head_rows=min(csv_head, 5))

    if suffix == ".ipynb":
        return _format_notebook(path, max_chars=max_chars)

    if suffix in DICT_EXTS:
        return _format_dict_or_config(path, max_chars=max_chars)

    if suffix in TEXT_EXTENSIONS or name_low in {"dockerfile", "makefile", ".gitignore", ".dockerignore"}:
        raw = path.read_text(encoding="utf-8", errors="replace")
        if len(raw) > max_chars:
            return raw[:max_chars] + "\n... [TRUNCATED FILE] ..."
        return raw

    # Fallback check: try reading small unknown files if valid UTF-8 without NUL bytes
    try:
        if path.stat().st_size <= 250_000:
            blob = path.read_bytes()
            if b"\x00" not in blob:
                text = blob.decode("utf-8", errors="strict")
                return text[:max_chars] + ("\n... [TRUNCATED] ..." if len(text) > max_chars else "")
    except Exception:
        pass

    return None


def iter_repository_to_compact_md(target_dir: Path, csv_head: int = 8, max_chars: int = 15000) -> str:
    """Iterate over target_dir and format entries as <path>:{\"<content>\"}."""
    if not target_dir.exists():
        return f"[TARGET_DIR_NOT_FOUND: {target_dir}]"

    files = sorted(
        [p for p in target_dir.rglob("*") if p.is_file() and not _should_skip_path(p, target_dir)],
        key=lambda p: str(p.relative_to(target_dir)).lower(),
    )

    entries: list[str] = []
    for file_path in files:
        content = _extract_file_representation(file_path, max_chars=max_chars, csv_head=csv_head)
        if content is None:
            continue
        rel_path = file_path.relative_to(target_dir).as_posix()
        escaped = _escape_braced_content(content)
        entries.append(f'{rel_path}:{{"{escaped}"}}')

    return ",\n".join(entries) if entries else "[NO_ITERABLE_FILES_FOUND]"


def collect_theory_markdowns(theory_dir: Path) -> str:
    """Concatenate all *.md files under background/theory/."""
    if not theory_dir.exists():
        return "[NO background/theory DIRECTORY FOUND]"

    md_files = sorted(theory_dir.rglob("*.md"), key=lambda p: str(p).lower())
    if not md_files:
        return "[NO *.md THEORY FILES FOUND IN background/theory]"

    blocks: list[str] = []
    for md_path in md_files:
        rel = md_path.relative_to(theory_dir.parent.parent).as_posix() if len(md_path.parents) >= 3 else md_path.name
        body = md_path.read_text(encoding="utf-8", errors="replace").strip()
        blocks.append(f"### Theory Source: `{rel}`\n\n{body}")
    return "\n\n---\n\n".join(blocks)


def build_context_bundle(
    repo_root: Path,
    mode: str,
    csv_head: int = 8,
    max_chars_per_file: int = 15000,
) -> str:
    mode_normalized = mode.strip().lower()
    if mode_normalized in {"own", "owncontext"}:
        folder_name = "owncontext"
    elif mode_normalized in {"other", "othercontext"}:
        folder_name = "othercontext"
    else:
        raise ValueError(f"Unsupported mode '{mode}'. Use 'own' (owncontext) or 'other' (othercontext).")

    ck_dir = repo_root / "contextknowledge"
    target_dir = ck_dir / folder_name
    profile_path = ck_dir / "personalprofile.md"
    sysprompt_path = ck_dir / "systemprompt.md"
    theory_dir = repo_root / "background" / "theory"

    profile_text = (
        profile_path.read_text(encoding="utf-8", errors="replace").strip()
        if profile_path.exists()
        else "[personalprofile.md not found]"
    )
    sysprompt_text = (
        sysprompt_path.read_text(encoding="utf-8", errors="replace").strip()
        if sysprompt_path.exists()
        else "[systemprompt.md not found]"
    )
    theory_text = collect_theory_markdowns(theory_dir)
    compact_repo_dump = iter_repository_to_compact_md(
        target_dir=target_dir,
        csv_head=csv_head,
        max_chars=max_chars_per_file,
    )

    sections = [
        f"# Context Knowledge Bundle — `{folder_name}`",
        "## 1. Personal & Professional Profile (`personalprofile.md`)",
        profile_text,
        "## 2. Existing Reference Theory (`background/theory/*.md`)",
        theory_text,
        f"## 3. Compacted Repository Context (`contextknowledge/{folder_name}`)",
        "```text\n" + compact_repo_dump + "\n```",
        "## 4. Cloud AI Instructions & Differential Gap Prompt (`systemprompt.md`)",
        sysprompt_text,
        (
            "## 5. Final Execution Directive\n"
            f"Using the profile above, compare the compacted repository from `contextknowledge/{folder_name}` "
            "against the theory in `background/theory/*.md`. List missing or required theory to reach the "
            "level of this repository, prioritize the learning sequence, and provide structured theory notes "
            "ready to be saved into `background/theory/`."
        ),
    ]
    return "\n\n".join(sections) + "\n"


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    default_root = script_dir.parent

    parser = argparse.ArgumentParser(
        description="Build compact Markdown context + theory comparison prompt from owncontext or othercontext."
    )
    parser.add_argument(
        "--mode",
        choices=["own", "other", "owncontext", "othercontext"],
        required=True,
        help="Target context folder: 'own' (owncontext) or 'other' (othercontext).",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=default_root,
        help="Project root directory (defaults to parent of contextknowledge/).",
    )
    parser.add_argument(
        "--csv-head",
        type=int,
        default=8,
        help="Number of rows to sample for tabular files (.csv/.tsv/DB tables).",
    )
    parser.add_argument(
        "--max-chars",
        type=int,
        default=15000,
        help="Maximum characters per individual file/notebook in the compact dump.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output Markdown path (defaults to contextknowledge/context_bundle_<mode>.md).",
    )
    args = parser.parse_args()

    canonical_mode = "own" if args.mode in {"own", "owncontext"} else "other"
    out_path = args.output or (args.root / "contextknowledge" / f"context_bundle_{canonical_mode}.md")
    out_path.parent.mkdir(parents=True, exist_ok=True)

    bundle = build_context_bundle(
        repo_root=args.root.resolve(),
        mode=canonical_mode,
        csv_head=args.csv_head,
        max_chars_per_file=args.max_chars,
    )
    out_path.write_text(bundle, encoding="utf-8")
    print(f"[OK] Generated context bundle at: {out_path}")


if __name__ == "__main__":
    main()
