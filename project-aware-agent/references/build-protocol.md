# Build, Change, and Reproducibility Protocol — Skill 1.6.5

## 1. Baseline and candidate

- Inspect the real project root, root file, includes, `.bib`, `.cls`, `.sty`, fonts, images, data, diagrams, scripts, CI, and existing PDF.
- Record Git branch/commit/status. Without Git, create an immutable baseline copy and SHA-256 list.
- Use a separate branch, worktree, sandbox, or fresh candidate copy. Never edit the user's only original.
- Determine the engine and bibliography backend from the project configuration or user instruction. Do not guess from a package name alone; XePersian can run under XeTeX or LuaTeX.

## 2. Minimal change policy

- Apply only changes authorized by the Job Ticket.
- Keep source formatting and unrelated content stable.
- Review `git diff --check` and the complete changed-file list.
- Do not run `git restore`, recursive deletion, remote install scripts, or package managers without permission and a verified recovery point.
- Shell escape is OFF by default. The project wrapper passes `-no-shell-escape`; enabling it requires the explicit `LATEX_SHELL_ESCAPE=on` override after approval. Network access during compilation is OFF where supported.

## 3. Build discipline

- Use the declared engine and backend (`latexmk`, XeLaTeX, LuaLaTeX, pdfLaTeX, Biber, or BibTeX as required).
- Keep `-halt-on-error` and file/line diagnostics enabled.
- Read the first root-cause error and distinguish it from cascading messages.
- Record TeX distribution, engine, package/tool versions, fonts, OS/container, build command, exit code, and hashes.
- A cache is an optimization, not a clean-build proof. Acceptance requires a clean build from a fresh extraction/checkout or equivalent isolated workspace.
- Do not claim byte-identical reproducibility unless repeated builds in the same pinned environment actually match. Otherwise compare source hashes, text, page geometry/count, fonts, and rendered-page differences.

## 4. Tool roles

| Tool | Proper role | Not a substitute for |
|---|---|---|
| `latexmk` | Build orchestration | Scientific review |
| `chktex` | Source lint | Compiler or proof checker |
| `latexindent` | Formatting | Semantic correction |
| `texcount` | Word-count estimate | Publisher-specific counting rules |
| `texlab` | Editor/LSP diagnostics | Clean build |
| `l3build` | Unit/regression tests for packages/classes | Mandatory testing for every thesis |
| `pdfinfo` / `pdffonts` | PDF metadata and font inventory | Visual inspection |
| `pdftotext` | Text extraction | RTL/layout correctness |
| `pdftoppm` | Page rendering | Human visual review |
| `latexdiff` / Git | Source comparison | Meaning-preservation proof |

Do not install or add tools merely to make the workflow look sophisticated. Check compatibility, licence, version, and a minimal test first.

## 5. CI and dependency pinning

For maintained repositories or repeated builds:
- checkout a known commit;
- pin TeX Live year or immutable container digest;
- install exact fonts/system dependencies;
- run the declared build/backend;
- run source-integrity checks, regression tests, PDF QA;
- upload PDF/logs/manifest as artifacts;
- fail on fatal errors and unresolved critical references;
- keep publish permissions separate from untrusted pull requests;
- pin third-party Actions to reviewed immutable SHAs in production.

## 6. OCR and handwriting

- Preserve original images as immutable inputs; keep crop/rotation variants separate.
- Separate transcription, human confirmation, typesetting, and scientific correction.
- Treat OCR as a draft. Mark uncertain tokens `[UNCLEAR]` with page/region coordinates.
- Verify exact code, model-weight, and asset licences separately.
- Compare original image, approved transcription, TEX, and rendered PDF for signs, indices, exponents, limits, matrix dimensions, Greek letters, and diagram orientation.

## 7. Builder handoff

Provide candidate source/PDF, changed-file list, diff, build command and exit status, logs, tests, environment manifest, PDF metadata/font/text/render QA, warnings, unresolved uncertainties, and a mapping from each Job Ticket requirement to implementation evidence.

Use a fresh output path for each lint report; the wrapper refuses existing files, including dependencies.
