# Mermaid diagrams

- `master-mindmap.mmd`: canonical editable mind map of LaTeX, AI, research retrieval (user notes, books, articles, official docs, lecture notes), evidence mapping, worktree isolation, CI, testing, security, OCR, and QA.
- `master-workflow.mmd`: canonical editable three-stage workflow with local-first note search, multilingual external discovery, metadata/full-text verification, evidence matrix, isolated candidate, regression gates, approval, and rollback.
- `master-mindmap-preview.pdf/svg`: Graphviz fallback preview generated from the mindmap hierarchy.
- `master-workflow-preview.pdf/svg`: Graphviz fallback preview generated from `master-workflow.dot`.
- `master-workflow.dot`: Graphviz source for the workflow fallback.

Mermaid CLI (`mmdc`) was not installed in the build environment. The PDF embeds Graphviz previews, not native Mermaid rendering. The `.mmd` files remain the editable source of truth.

## Rebuild the mind map fallback

```bash
python3 scripts/render_mindmap_fallback.py diagrams/master-mindmap.mmd --out diagrams/master-mindmap-preview
```

The parser ignores leading Mermaid `%%` comment lines and supports only the plain-label, two-space-indented `mindmap` subset documented by the script. It does not render arbitrary Mermaid syntax.

## Rebuild the workflow fallback

```bash
dot -Tpdf diagrams/master-workflow.dot -o diagrams/master-workflow-preview.pdf
dot -Tsvg diagrams/master-workflow.dot -o diagrams/master-workflow-preview.svg
```

When Ghostscript (`gs`) is installed, normalize fallback PDFs to PDF 1.5 before inclusion by `xdvipdfmx`. Keep `.mmd` and `.dot` synchronized and disclose the fallback renderer.
