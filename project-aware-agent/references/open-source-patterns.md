# Open-source engineering patterns for a three-stage LaTeX workflow

**Checked:** ۱۹ آذر ۱۴۰۵ (10 December 2026)

This is a pattern study, not a product ranking, security audit, or endorsement. Features below are taken from public repository documentation and may change. The maturity column is deliberately conservative: repository activity, tests, release history, and documentation matter more than star counts.

## Repository patterns

| Project | Publicly documented pattern | Transfer into the workflow | Boundary / caution |
|---|---|---|---|
| [LaTeX Workshop](https://github.com/James-Yu/LaTeX-Workshop) | Editor integration around `latexmk` recipes, optional ChkTeX linting, `latexindent` formatting, PDF preview and SyncTeX. Current README requires VS Code 1.114.0 or later. | Separate editor diagnostics, formatting, build orchestration, and PDF review; use the project build recipe rather than inventing a second build chain. | An editor extension is not a scientific reviewer. Check the VS Code minimum version before upgrading; formatting must be diff-reviewed. |
| [TexLab](https://github.com/latex-lsp/texlab) | Language Server Protocol implementation; workspace-aware features, configurable build and forward search, unit/integration tests. Latest release observed: v5.26.0 (25 June 2026). | Maintain a project dependency map; use LSP for navigation/diagnostics and tests for the tooling itself. | LSP diagnostics do not replace the real compiler or PDF inspection. |
| [l3build](https://github.com/latex3/l3build) | Unit tests, automated typesetting of code sources, and packaging for CTAN. CTAN listed version 2026-09-09 on the inspection date. | When developing `.sty`, `.cls`, macros, or reusable LaTeX components, add focused tests and regression fixtures; package from a controlled manifest. | It is primarily a LaTeX package-development tool, not a mandatory test runner for every thesis or article. |
| [Tectonic](https://github.com/tectonic-typesetting/tectonic) | Self-contained TeX/LaTeX engine with managed bundles; bundle manifests and SHA-256 metadata are documented. Project site listed 0.17.0 (27 July 2026). | Pin the engine/bundle version and record dependency identity; distinguish a cache from a clean reproducible build. | Engine compatibility differs from a full TeX Live installation; the issue tracker also lists reports involving long BibTeX author lists, accented names, and build failures. Test fonts, bibliography backends, shell escape, package availability, and real project references before adopting it. |
| [latex-action](https://github.com/xu-cheng/latex-action) | Containerized TeX Live CI, selectable TeX Live year, multiple engines, additional fonts/system packages, PDF artifact upload. Release 4.1.0 supports TeX Live 2026. | Build on push and pull request in a declared environment; store PDF and logs as CI artifacts; pin the TeX Live year or image digest. | Third-party Actions are supply-chain dependencies. Pin immutable action SHAs in production and do not expose secrets to untrusted PRs. |
| [ColTex](https://github.com/coltexeditor/coltex) | Private-copy agent edits, test compilation, per-change diff, versioning before apply, and rollback if the build regresses; README says TeX runs in a sandboxed container without internet access. The public history showed 66 commits at inspection. | Use candidate copies, compile before acceptance, inspect diffs, create a version before applying, and rollback failed changes. | README feature claims and commit counts are not an independent security audit. Verify implementation, permissions, image provenance, and licence before deployment. |
| [Refract](https://github.com/Use-Refract/Refract) | Agent works in a separate Git worktree; file-level diffs can be accepted or rejected; citation checks and optional bubblewrap compile sandbox are documented. | Isolate agent edits in a worktree; review per-file changes; keep project-specific rules versioned; restrict compile access and network. | Critical: the documented personal profile can run Tectonic with server permissions when sandboxing is unset. Do not treat worktree isolation as compile isolation; configure and verify the sandbox and authentication for multi-user use. |
| [TexGuardian](https://github.com/arcAman07/TexGuardian) | Researcher-focused CLI; README describes a multi-step pipeline, citation checks, PDF rendering/vision review, unified diff approval, and rollback checkpoints. MIT licence; 58 commits visible at the access date. | Borrow explicit patch approval, checkpoints, and separate citation/visual checks; require an auditable change list. | README shows AWS Bedrock/OpenRouter and vision-model use; review manuscript-data handling and provider terms before use. README features are not an independent quality/security audit; do not pipe remote installers into a shell. |
| [Pine](https://github.com/cpalappillil/pine) | Local-first Codex workspace, read-only file operations, network-disabled Docker compilation, compile-before-commit, recovery drafts and test gates. Two commits were visible at inspection. | Separate planning/suggest/agent modes; compile before commit; keep recovery copies; use network-disabled build containers. | Very early-stage repository; treat it as an emerging design example, not a mature production guarantee. |
| [LatentDraft](https://github.com/tchauffi/LatentDraft) | Local multi-file editor with Tectonic preview, SyncTeX, agent-proposed accept/reject diffs, bibliography checks and provider options. The repository history showed 41 commits at inspection. | Keep local projects as ordinary files; review agent diffs; compile and inspect before accepting; verify citations online only when explicitly enabled. | README describes a single-user local tool with no authentication and loopback default. Do not expose it to an untrusted network; review OS-specific Python sandbox limits and external-provider data handling. |

## Engineering rules derived from the patterns

1. **Baseline before edit:** record Git status/commit or SHA-256 of an immutable copy.
2. **Isolate changes:** prefer a branch/worktree or fresh candidate copy; never edit the only original in place.
3. **Diff before apply:** inspect the complete changed-file list and patch; reject unrelated formatting churn.
4. **Compile before commit:** build the candidate, inspect the final log, and run regression tests before acceptance.
5. **Version before apply:** preserve a recoverable checkpoint; rollback a candidate that introduces a regression.
6. **Least privilege:** read-only by default; limit writable paths; disable shell escape and network access unless the Job Ticket explicitly authorizes a narrow exception.
7. **Pin the environment:** record TeX Live year, engine, package/tool versions, fonts, OS/container digest, and bibliography backend.
8. **Separate test layers:** lint, static source checks, unit/regression tests, clean build, PDF QA, visual comparison, and scientific review are different gates.
9. **CI as evidence:** run on pushes and pull requests; retain PDF, logs, test reports, and dependency metadata as artifacts.
10. **Human review for meaning:** an agent may suggest citations, rewrite prose, or modify equations, but no semantic/scientific change is accepted without the user's authorization and independent verification.
11. **Do not overstate reproducibility:** byte-identical PDFs require controlled timestamps, metadata, fonts, and toolchain. If not achieved, compare source hashes, extracted text, page geometry, font inventory, and page renders instead.
12. **Do not confuse a feature with assurance:** a self-hosted label, sandbox option, passing build, or public source tree is not by itself a security, privacy, scientific, or accessibility audit.

## Source register and licence snapshots

- ColTex declares AGPL-3.0 and describes sandboxed compilation and test-compiled diff-based agent edits. Third-party components retain their own licences: inspect its `NOTICE` file.
- Pine declares MIT and exposes a `SECURITY.md`; its inspected README describes a network-disabled Docker compiler and compile-before-commit behavior. The inspected history was still very small (two commits).
- Refract links an MIT licence and documents separate Git worktrees and compile sandbox options.
- LatentDraft declares AGPL-3.0; its README describes a local single-user service with no authentication and a loopback default. Review the OS-specific sandbox and provider-data boundaries before use.
- TexLab declares GPL-3.0 and documents unit/integration tests (`cargo test`).
- l3build declares LPPL-1.3c and describes unit testing and CTAN packaging.
- LaTeX Workshop links an MIT licence; its documentation recommends `latexmk`, with ChkTeX and `latexindent` as optional tools.
- latex-action declares MIT and documents selectable TeX Live versions, engines, extra fonts, and artifact workflows.
- Tectonic's repository and bundle documentation were reviewed for engine and bundle behavior; consult the current licence file and package/bundle terms before redistribution.

A licence snapshot is not legal advice. Check the current repository licence and all bundled dependencies at the time of use. Code, model weights, fonts, datasets, and assets may have different terms.

## What was deliberately not copied

- No automatic remote installer execution.
- No automatic publication or push from an AI edit.
- No default shell escape or unrestricted network access during compilation.
- No automatic font substitution.
- No assumption that an AI workspace's own reviewer is independent.
- No claim that every document needs `l3build`; it is selected when testing package/class code is relevant.
