# Read-only Reviewer Checklist — Skill 1.6.5

## Independence declaration
- [ ] `EXTERNAL_REVIEWER`, `SEPARATE_AGENT`, or `SEQUENTIAL_SELF_REVIEW` is declared accurately.
- [ ] A sequential self-review is not described as fully independent.

## Gate 0 — Request, baseline, and evidence
- [ ] Original request and approved Job Ticket are available.
- [ ] Baseline Git commit/status or SHA-256 snapshot is recorded.
- [ ] Candidate workspace is separate from the user's only original.
- [ ] Candidate source, bibliography, class/style files, fonts, images, diagrams, and data are present.
- [ ] Build command, engine, TeX distribution, tool versions, fonts, and environment manifest are supplied.
- [ ] Changed-file list and complete diff are supplied.

## Gate 1 — Build and dependency correctness
- [ ] Clean build succeeds from a fresh extraction/checkout with the declared engine/backend.
- [ ] No fatal errors or unresolved critical citations/references remain.
- [ ] Required fonts resolve and appear correctly; no silent substitution occurred.
- [ ] Included source files and local assets are accounted for; static-checker limits are disclosed.
- [ ] Shell escape, network access, and installation followed the Job Ticket.

## Gate 2 — Change integrity and regression
- [ ] Diff contains only authorized changes; `git diff --check` passes.
- [ ] Protected equations, values, citations, author order, and meaning are preserved unless R3 approval exists.
- [ ] Relevant unit/regression tests pass; changed macros/environments have minimal tests where practical.
- [ ] Build is not based solely on stale cache or stale rendered pages.
- [ ] Candidate rebuilds from a clean extraction/checkout.
- [ ] Rejection/rollback leaves the baseline intact.

## Gate 3 — PDF and visual correctness
- [ ] PDF metadata, page size/count, font inventory, text extraction, and rendered-page count are checked.
- [ ] Cover, representative body text, dense tables, figures, equations, bibliography, and warning pages are inspected.
- [ ] Long/high-risk documents receive full-page inspection or a justified sampling plan plus visual-diff review.
- [ ] No accidental blank/orphan pages, widows/orphans, clipping, overlap, broken glyphs, or stale references remain.
- [ ] RTL/LTR order, Persian numerals, math digits, and code fonts are visually correct.

## Gate 4 — Research and evidence
- [ ] Research mode and brief are declared accurately.
- [ ] Relevant user-supplied conversation, Project, Library, and authorized connector materials were searched first.
- [ ] Exact external platforms, queries, filters, dates, and scope are recorded.
- [ ] Books, peer-reviewed articles, official docs, preprints, and lecture notes are classified correctly.
- [ ] Edition/ISBN/DOI/title/author/year/venue are checked against publisher or trusted official records where relevant.
- [ ] Metadata-only, abstract-only, preview-only, full-text-reviewed, and user-file-reviewed states are distinguished.
- [ ] Each substantive revised claim maps to an exact inspected page/section/theorem/equation or file location.
- [ ] Corrections/retractions, version-of-record relations, duplicates, and citation chaining are checked where relevant.
- [ ] Search gaps, inaccessible sources, and `NOT RUN` routes are disclosed.
- [ ] Copyright, paywalls, access controls, and asset licences were respected.

## Gate 5 — Content and mathematical correctness
- [ ] Mathematical derivations are independently checked, not merely compiled.
- [ ] Scientific claims, data, quotations, and bibliography metadata are not fabricated.
- [ ] Source-derived claims are cited near the claim; repository README claims are labelled as project-reported features.
- [ ] Software repositories are distinguished from peer-reviewed research.
- [ ] OCR/transcription is compared with immutable source images when applicable.

## Verdict

Choose exactly one:
- `ACCEPTED`
- `ACCEPTED_WITH_WARNINGS`
- `REJECTED`

For every warning/rejection record severity, file/line/page/log evidence, reproduction command, expected correction, and retest. Mark unavailable checks `NOT RUN`; never convert untested items to PASS.
