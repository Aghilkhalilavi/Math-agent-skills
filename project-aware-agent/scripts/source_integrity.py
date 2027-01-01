#!/usr/bin/env python3
"""Check citation, cross-reference, and local-asset integrity in a LaTeX project.

This is a lightweight static checker, not a full TeX/BibTeX parser. It follows
literal \\input/\\include dependencies recursively, understands common BibTeX and
BibLaTeX resource commands, and deliberately ignores literal code environments.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

LITERAL_ENVS = (
    "lstlisting", "verbatim", "Verbatim", "minted", "alltt", "verbatimtab",
)
CITATION_PATTERN = re.compile(
    r"\\(?:[A-Za-z]*cite[A-Za-z]*|nocite)\*?(?:\[[^\]]*\]){0,2}\s*\{([^{}]+)\}"
)
REFERENCE_PATTERN = re.compile(
    r"\\(?:ref|eqref|autoref|cref|Cref|pageref|nameref|vref|Vref|cpageref|Cpageref)"
    r"\*?(?:\[[^\]]*\])?\s*\{([^{}]+)\}"
)


def strip_literal_blocks(source: str) -> str:
    for env in LITERAL_ENVS:
        source = re.sub(
            rf"\\begin\{{{re.escape(env)}\*?\}}.*?\\end\{{{re.escape(env)}\*?\}}",
            "",
            source,
            flags=re.S,
        )
    return source


def strip_comments(source: str) -> str:
    """Remove TeX comments while respecting escaped percent signs."""
    cleaned: list[str] = []
    for line in source.splitlines():
        cut_at = None
        for index, char in enumerate(line):
            if char != "%":
                continue
            slash_count = 0
            cursor = index - 1
            while cursor >= 0 and line[cursor] == "\\":
                slash_count += 1
                cursor -= 1
            if slash_count % 2 == 0:
                cut_at = index
                break
        cleaned.append(line if cut_at is None else line[:cut_at])
    return "\n".join(cleaned)



def strip_inactive(source: str) -> str:
    """Skip TeX comments and literal environments in their original order.

    This is still a static subset, not a TeX tokenizer with dynamic catcodes.
    """
    envs = "|".join(map(re.escape, LITERAL_ENVS))
    tokens = re.compile(r"\\begin\{(" + envs + r"\*?)\}|\\verb\*?(?![A-Za-z])([^\w\s])|\\[^\n]|%[^\n]*")
    pieces = []
    cursor = 0
    while match := tokens.search(source, cursor):
        pieces.append(source[cursor:match.start()])
        cursor = match.end()
        if match.group(1):
            end = re.search(r"\\end\{" + re.escape(match.group(1)) + r"\}", source[cursor:])
            cursor = cursor + end.end() if end else len(source)
            pieces.append("\n")
        elif match.group(2):
            end = source.find(match.group(2), cursor)
            newline = source.find("\n", cursor)
            if end != -1 and (newline == -1 or end < newline):
                cursor = end + 1
            pieces.append(" ")
        elif not match.group(0).startswith("%"):
            pieces.append(match.group(0))
    pieces.append(source[cursor:])
    return "".join(pieces)

def split_keys(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


def is_within(path: Path, root: Path) -> bool:
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def resolve_named_file(root: Path, name: str, default_suffix: str | None = None) -> Path | None:
    raw = name.strip()
    if not raw:
        return None
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root / candidate
    choices = [candidate]
    if default_suffix and not candidate.suffix:
        choices.append(candidate.with_suffix(default_suffix))
    for choice in choices:
        try:
            resolved = choice.resolve()
        except OSError:
            continue
        if resolved.is_file():
            return resolved
    return None


def graphic_search_dirs(active: str, root: Path) -> list[Path]:
    dirs = [root]
    for group in re.findall(r"\\graphicspath\s*\{((?:\s*\{[^{}]*\})+)\}", active):
        for item in re.findall(r"\{([^{}]+)\}", group):
            candidate = Path(item.strip())
            if not candidate.is_absolute():
                candidate = root / candidate
            dirs.append(candidate.resolve())
    # Preserve order while removing duplicates.
    return list(dict.fromkeys(dirs))


def asset_exists(search_dirs: list[Path], item: str, kind: str) -> tuple[Path | None, Path | None]:
    candidate = Path(item.strip())
    extensions: tuple[str, ...] = ()
    if kind == "graphics" and not candidate.suffix:
        extensions = (".pdf", ".png", ".jpg", ".jpeg", ".svg", ".eps", ".webp")
    elif kind == "tex" and not candidate.suffix:
        extensions = (".tex",)
    choices = [candidate]
    choices.extend(candidate.with_suffix(ext) for ext in extensions)
    for directory in search_dirs:
        for choice in choices:
            path = choice if choice.is_absolute() else directory / choice
            try:
                resolved = path.resolve()
            except OSError:
                continue
            if resolved.is_file():
                return resolved, None
    return None, None


def read_bib_keys(path: Path) -> list[str]:
    text = path.read_text(encoding="utf-8", errors="replace")
    text = re.sub(r"(?m)^\s*%.*$", "", text)
    return re.findall(r"@(?!(?:comment|string|preamble)\b)[A-Za-z]+\s*\{\s*([^,\s]+)", text, flags=re.I)


def inspect(tex_path: Path) -> dict:
    root = tex_path.resolve().parent
    visited: set[Path] = set()
    source_names: list[str] = []
    citations: list[str] = []
    nocite_all = False
    bibitems: list[str] = []
    labels: list[str] = []
    refs: list[str] = []
    graphics: list[str] = []
    listings: list[str] = []
    inputs: list[str] = []
    bib_names: list[str] = []
    missing_assets: list[dict] = []
    external_dependencies: list[dict] = []
    shared_graphic_dirs: list[Path] = [root]

    def scan(path: Path) -> None:
        nonlocal nocite_all
        resolved = path.resolve()
        if resolved in visited:
            return
        visited.add(resolved)
        source_name = resolved.relative_to(root).as_posix() if is_within(resolved, root) else str(resolved)
        source_names.append(source_name)
        original = resolved.read_text(encoding="utf-8", errors="replace")
        active = strip_inactive(original)

        for match in CITATION_PATTERN.finditer(active):
            citation_keys = split_keys(match.group(1))
            if match.group(0).lstrip().startswith(r"\nocite") and "*" in citation_keys:
                nocite_all = True
            citations.extend(key for key in citation_keys if key != "*")
        bibitems.extend(
            key for match in re.finditer(r"\\bibitem(?:\[[^\]]*\])?\s*\{([^}]+)\}", active)
            for key in split_keys(match.group(1))
        )
        labels.extend(
            key for match in re.finditer(r"\\label\s*\{([^}]+)\}", active)
            for key in split_keys(match.group(1))
        )
        refs.extend(key for match in REFERENCE_PATTERN.finditer(active) for key in split_keys(match.group(1)))
        refs.extend(
            key for match in re.finditer(r"\\hyperref\s*\[([^\]]+)\]", active)
            for key in split_keys(match.group(1))
        )

        local_graphics = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\s*\{([^}]+)\}", active)
        local_listings = re.findall(r"\\lstinputlisting(?:\[[^\]]*\])?\s*\{([^}]+)\}", active)
        local_listings.extend(re.findall(r"\\inputminted(?:\[[^\]]*\])?\s*\{[^{}]+\}\s*\{([^}]+)\}", active))
        graphics.extend(local_graphics)
        listings.extend(local_listings)
        for directory in graphic_search_dirs(active, root):
            if directory not in shared_graphic_dirs:
                shared_graphic_dirs.append(directory)

        for item in local_graphics:
            found, _ = asset_exists(shared_graphic_dirs, item, "graphics")
            if found is None:
                missing_assets.append({"kind": "graphics", "path": item, "source": source_name})
            elif not is_within(found, root):
                external_dependencies.append({"kind": "graphics", "path": str(found), "source": source_name})

        for item in local_listings:
            found = resolve_named_file(root, item)
            if found is None:
                missing_assets.append({"kind": "listing", "path": item, "source": source_name})
            elif not is_within(found, root):
                external_dependencies.append({"kind": "listing", "path": str(found), "source": source_name})

        # Check and recursively scan literal TeX inputs/includes.
        local_inputs = re.findall(r"\\(?:input|include)\s*\{([^}]+)\}", active)
        for item in local_inputs:
            inputs.append(item)
            found = resolve_named_file(root, item, ".tex")
            if found is None:
                missing_assets.append({"kind": "input", "path": item, "source": source_name})
            elif not is_within(found, root):
                external_dependencies.append({"kind": "input", "path": str(found), "source": source_name})
            else:
                scan(found)

        for match in re.finditer(r"\\addbibresource(?:\[[^\]]*\])?\s*\{([^}]+)\}", active):
            bib_names.append(match.group(1).strip())
        for match in re.finditer(r"\\bibliography\s*\{([^}]+)\}", active):
            bib_names.extend(split_keys(match.group(1)))

    scan(tex_path.resolve())

    bib_files: list[Path] = []
    for item in dict.fromkeys(bib_names):
        found = resolve_named_file(root, item, ".bib")
        if found is None:
            missing_assets.append({"kind": "bibliography", "path": item, "source": "bibliography command"})
        elif not is_within(found, root):
            external_dependencies.append({"kind": "bibliography", "path": str(found), "source": "bibliography command"})
        else:
            bib_files.append(found)

    bib_keys: list[str] = []
    for path in bib_files:
        bib_keys.extend(read_bib_keys(path))

    bib_counts = Counter([*bibitems, *bib_keys])
    label_counts = Counter(labels)
    missing_citations = sorted(set(citations) - set(bib_counts))
    uncited_bibliography_entries = [] if nocite_all else sorted(set(bib_counts) - set(citations))
    missing_references = sorted(set(refs) - set(labels))
    duplicate_bibitems = sorted(key for key, count in bib_counts.items() if count > 1)
    duplicate_labels = sorted(key for key, count in label_counts.items() if count > 1)

    report = {
        "source": tex_path.name,
        "source_files_scanned": sorted(set(source_names)),
        "source_file_count": len(set(source_names)),
        "citation_occurrences": len(citations),
        "unique_citation_keys": len(set(citations)),
        "bibliography_files": [p.relative_to(root).as_posix() for p in bib_files],
        "bibliography_entries": len(bibitems) + len(bib_keys),
        "unique_bibliography_entries": len(set([*bibitems, *bib_keys])),
        "missing_citations": missing_citations,
        "uncited_bibliography_entries": uncited_bibliography_entries,
        "duplicate_bibliography_keys": duplicate_bibitems,
        "active_label_count": len(labels),
        "duplicate_labels": duplicate_labels,
        "active_reference_count": len(refs),
        "missing_references": missing_references,
        "assets_checked": {
            "graphics": graphics,
            "listings": listings,
            "inputs": inputs,
        },
        "missing_assets": missing_assets,
        "external_dependencies": external_dependencies,
        "limitations": [
            "Static regular-expression analysis; not a full TeX, BibTeX, or BibLaTeX parser.",
            "Macro-generated paths, conditional branches, custom citation macros, and TeX search-path settings may not be resolved.",
            "External dependencies are reported but not recursively inspected.",
        ],
    }
    report["status"] = "PASS" if not any((missing_citations, duplicate_bibitems, duplicate_labels, missing_references, missing_assets)) else "FAIL"
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tex", nargs="?", default="main.tex", help="main LaTeX source")
    parser.add_argument("--output", help="write JSON report to this path")
    args = parser.parse_args()

    path = Path(args.tex).resolve()
    if not path.is_file():
        print(f"ERROR: source file not found: {path}", file=sys.stderr)
        return 2

    try:
        report = inspect(path)
    except (OSError, UnicodeError) as exc:
        print(f"ERROR: unable to inspect project: {exc}", file=sys.stderr)
        return 2
    payload = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(payload, encoding="utf-8")
    print(payload, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
