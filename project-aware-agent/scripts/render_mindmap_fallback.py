#!/usr/bin/env python3
"""Render the plain-label Mermaid mindmap subset to SVG/PDF with Graphviz.

The .mmd remains the canonical editable source. This fallback is not Mermaid CLI
and deliberately supports only `mindmap` plus two-space indentation and plain
labels. It is used only when `mmdc` is unavailable. If Ghostscript is available,
the generated PDF is normalized to PDF 1.5 to avoid xdvipdfmx compatibility warnings.
"""
from pathlib import Path
import argparse
import shutil
import subprocess
import sys


def parse(path: Path):
    lines = path.read_text(encoding="utf-8").splitlines()
    start_index = next(
        (i for i, line in enumerate(lines)
         if line.strip() and not line.lstrip().startswith("%%")),
        None,
    )
    if start_index is None or lines[start_index].strip() != "mindmap":
        raise ValueError("The first non-comment line must be 'mindmap'.")
    nodes = []
    stack = []
    root_seen = False
    for no, raw in enumerate(lines[start_index + 1:], start=start_index + 2):
        if not raw.strip() or raw.lstrip().startswith("%%"):
            continue
        leading = raw[:len(raw) - len(raw.lstrip())]
        if "\t" in leading:
            raise ValueError(f"Line {no}: tabs are not allowed; indent with two spaces per level.")
        prefix = raw[:len(raw) - len(raw.lstrip(" "))]
        if len(prefix) % 2:
            raise ValueError(f"Line {no}: indentation must use multiples of two spaces.")
        depth = len(prefix) // 2
        label = raw.strip()
        if depth == 1 and label.startswith("root((") and label.endswith("))"):
            label = label[6:-2]
        if depth < 1:
            raise ValueError(f"Line {no}: mindmap nodes must be indented by at least two spaces.")
        if depth == 1:
            if root_seen:
                raise ValueError(f"Line {no}: multiple depth-1 roots are not supported; keep one root node.")
            root_seen = True
        if depth > len(stack) + 1:
            raise ValueError(f"Line {no}: skipped a hierarchy level.")
        node_id = f"n{len(nodes)}"
        parent = stack[depth - 2] if depth > 1 else None
        stack = stack[:depth - 1] + [node_id]
        nodes.append((node_id, label, depth, parent))
    if not nodes or nodes[0][2] != 1 or not root_seen:
        raise ValueError("The first node must be the single root at two spaces.")
    return nodes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    out = args.out or args.source.with_name(args.source.stem + "-preview")
    nodes = parse(args.source)
    dot = [
        'digraph Mindmap {',
        '  graph [layout=twopi, root="n0", overlap=false, splines=true, bgcolor="white", pad="0.20", sep="+12"];',
        '  node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=13, color="#8AA0B3", fillcolor="#F3F6F9", fontcolor="#18324B", margin="0.16,0.10", penwidth=1.1];',
        '  edge [color="#91A6B8", penwidth=1.2];'
    ]
    for node_id, label, depth, parent in nodes:
        safe = label.replace("\\", "\\\\").replace('"', '\\"')
        if depth == 1:
            dot.append(f'  {node_id} [label="{safe}", shape=ellipse, fillcolor="#18324B", fontcolor="white", color="#18324B", fontsize=17, penwidth=1.8];')
        elif depth == 2:
            dot.append(f'  {node_id} [label="{safe}", fillcolor="#EAF2F8", color="#2C6E9B", fontsize=13];')
        else:
            dot.append(f'  {node_id} [label="{safe}", fillcolor="#F3F7F7", color="#6D9A98", fontsize=12];')
        if parent:
            dot.append(f'  {parent} -> {node_id};')
    dot.append("}")
    out.parent.mkdir(parents=True, exist_ok=True)
    dot_path = out.with_suffix(".dot")
    svg_path = out.with_suffix(".svg")
    pdf_path = out.with_suffix(".pdf")
    dot_path.write_text("\n".join(dot) + "\n", encoding="utf-8")
    subprocess.run(["dot", "-Ktwopi", "-Tsvg", str(dot_path), "-o", str(svg_path)], check=True)
    raw_pdf_path = out.with_name(out.stem + ".graphviz-raw.pdf")
    subprocess.run(["dot", "-Ktwopi", "-Tpdf", str(dot_path), "-o", str(raw_pdf_path)], check=True)
    gs = shutil.which("gs")
    if gs:
        subprocess.run([
            gs, "-q", "-dSAFER", "-dBATCH", "-dNOPAUSE",
            "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.5",
            "-dPDFSETTINGS=/prepress", "-dEmbedAllFonts=true",
            "-dSubsetFonts=true", f"-sOutputFile={pdf_path}", str(raw_pdf_path),
        ], check=True)
        raw_pdf_path.unlink(missing_ok=True)
        pdf_note = "PDF normalized to 1.5 with Ghostscript"
    else:
        raw_pdf_path.replace(pdf_path)
        pdf_note = "WARNING: Ghostscript not found; Graphviz PDF version retained and may trigger an xdvipdfmx compatibility warning"
    print(f"Parsed {len(nodes)} nodes from {args.source}")
    print(f"Fallback preview (not native Mermaid): {svg_path}, {pdf_path}")
    print(pdf_note)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(2)
