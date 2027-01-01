#!/usr/bin/env python3
"""Create an offline build-environment and source-integrity manifest.

This records versions and SHA-256 hashes; it does not prove that a PDF is
byte-reproducible or that all dynamically generated TeX dependencies were found.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

VERSION_COMMANDS = {
    "latexmk": ["latexmk", "-v"],
    "xelatex": ["xelatex", "--version"],
    "lualatex": ["lualatex", "--version"],
    "pdflatex": ["pdflatex", "--version"],
    "bibtex": ["bibtex", "--version"],
    "biber": ["biber", "--version"],
    "chktex": ["chktex", "--version"],
    "latexindent": ["latexindent", "--version"],
    "l3build": ["l3build", "--version"],
    "tectonic": ["tectonic", "--version"],
    "pdfinfo": ["pdfinfo", "-v"],
    "ghostscript": ["gs", "--version"],
    "dot": ["dot", "-V"],
    "mmdc": ["mmdc", "--version"],
}
SOURCE_SUFFIXES = {
    ".tex", ".bib", ".cls", ".sty", ".mmd", ".dot", ".py", ".sh",
    ".md", ".yml", ".yaml", ".json", ".toml", ".cfg", ".rc",
    ".ttf", ".otf", ".png", ".jpg", ".jpeg", ".svg", ".eps",
}
CONFIG_NAMES = {".latexmkrc", "latexmkrc", ".chktexrc", ".gitignore", ".editorconfig"}
EXCLUDED_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", "node_modules"}


def run_version(command: list[str], timeout_seconds: float = 8.0) -> dict:
    executable = command[0]
    path = shutil.which(executable)
    if not path:
        return {"available": False, "path": None, "version": None}
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=timeout_seconds, check=False)
        text = (proc.stdout or proc.stderr).strip().splitlines()
        return {
            "available": True,
            "path": path,
            "exit_code": proc.returncode,
            "version": " | ".join(text[:2])[:500],
        }
    except Exception as exc:  # version reporting must not stop manifest generation
        return {"available": True, "path": path, "version_error": str(exc)}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def collect_sources(root: Path, excluded_paths: set[Path] | None = None, skipped: list[dict] | None = None) -> list[dict]:
    records = []
    excluded_paths = {p.resolve() for p in (excluded_paths or set())}
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS and d not in {"reports", "build", "_minted"})
        for name in sorted(files):
            path = Path(current) / name
            if path.suffix.lower() not in SOURCE_SUFFIXES and name not in CONFIG_NAMES:
                continue
            try:
                resolved = path.resolve()
                if resolved in excluded_paths:
                    continue
                try:
                    resolved.relative_to(root)
                except ValueError:
                    if skipped is not None:
                        skipped.append({"path": path.relative_to(root).as_posix(), "reason": "external symlink target not inspected"})
                    continue
                rel = path.relative_to(root).as_posix()
                records.append({"path": rel, "size_bytes": path.stat().st_size, "sha256": sha256(path)})
            except (OSError, RuntimeError) as exc:
                if skipped is not None:
                    skipped.append({"path": path.relative_to(root).as_posix(), "reason": str(exc)})
                continue
    return records


def font_match(family: str) -> dict:
    fc_match = shutil.which("fc-match")
    if not fc_match:
        return {"available": False, "match": None}
    try:
        proc = subprocess.run([fc_match, "--format", "%{family}\t%{style}\t%{file}", family], capture_output=True, text=True, timeout=5, check=False)
        fields = proc.stdout.strip().split("\t", 2)
        if proc.returncode or len(fields) != 3:
            return {"available": False, "match": None}
        families, style, file = fields
        exact = family.casefold() in {x.strip().casefold() for x in families.split(",")}
        return {"available": exact, "match": f"{families}: {style} ({file})", "fallback": not exact,
                "sha256": sha256(Path(file)) if exact and Path(file).is_file() else None}
    except Exception as exc:
        return {"available": False, "error": str(exc)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="project root")
    parser.add_argument("--root-file", default=None, help="main TeX file, relative to root")
    parser.add_argument("--pdf", default=None, help="built PDF, relative to root")
    parser.add_argument("--output", default="build-manifest.json", help="JSON output path")
    parser.add_argument("--version-timeout", type=float, default=8.0, help="per-tool version probe timeout in seconds (default: 8)")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"ERROR: project root not found: {root}", file=sys.stderr)
        return 2

    versions = {name: run_version(cmd, args.version_timeout) for name, cmd in VERSION_COMMANDS.items()}
    root_file = (root / args.root_file).resolve() if args.root_file else None
    pdf_file = (root / args.pdf).resolve() if args.pdf else None
    output = Path(args.output)
    if not output.is_absolute():
        output = root / output
    output = output.resolve()

    for label, path in (("root_file", root_file), ("pdf", pdf_file)):
        if path is not None and not path.is_file():
            print(f"ERROR: {label} does not exist: {path}", file=sys.stderr)
            return 2
        if path is not None:
            try:
                path.relative_to(root)
            except ValueError:
                print(f"ERROR: {label} must be inside the project root: {path}", file=sys.stderr)
                return 2
    if output in {root_file, pdf_file}:
        print("ERROR: manifest output must not overwrite the root source or PDF.", file=sys.stderr)
        return 2

    if output.exists():
        try:
            previous = json.loads(output.read_text(encoding="utf-8"))
            if not isinstance(previous, dict) or not {"schema_version", "generated_at_utc", "source_files", "tools", "project_root"} <= previous.keys():
                raise ValueError("not a recognized build manifest")
        except (OSError, ValueError, UnicodeError) as exc:
            print(f"ERROR: refusing to overwrite existing non-manifest file: {output} ({exc})", file=sys.stderr)
            return 2
    skipped_sources: list[dict] = []
    sources = collect_sources(root, {output}, skipped_sources)
    manifest = {
        "schema_version": "1.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "project_root": ".",
        "root_file": root_file.relative_to(root).as_posix() if root_file else None,
        "pdf": None,
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "tools": versions,
        "fonts": {
            "XB Niloofar": font_match("XB Niloofar"),
            "Amiri": font_match("Amiri"),
            "DejaVu Serif": font_match("DejaVu Serif"),
            "DejaVu Sans Mono": font_match("DejaVu Sans Mono"),
        },
        "source_files": sources,
        "skipped_sources": skipped_sources,
        "limitations": [
            "This manifest records observed tools and hashes; it does not prove byte-identical reproducibility.",
            "Dynamic TeX dependencies, macro-generated paths, system font substitution, and remote resources may not be fully enumerated.",
            "A clean build and independent PDF/content review remain required.",
        ],
    }
    if pdf_file:
        manifest["pdf"] = {
            "path": pdf_file.relative_to(root).as_posix(),
            "size_bytes": pdf_file.stat().st_size,
            "sha256": sha256(pdf_file),
        }

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote build manifest: {output}")
    print(f"Source files hashed: {len(manifest['source_files'])}")
    print(f"Available tools: {sum(1 for item in versions.values() if item.get('available'))}/{len(versions)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
