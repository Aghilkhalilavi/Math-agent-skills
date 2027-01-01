# Hierarchy and regression audit — Harness 1.1.0

Scope: offline audit of the accepted 2027-01-01 archive, concentrating on the
orchestration and integration boundaries, not a line-by-line audit of every
module or of upstream repositories. Historical QA remains unchanged.
Predecessor ZIP SHA-256:
`1217b19fd6670e1af651e1825a04b6865fa6e187bd95141166843527e5921b1e`.

## Reproduced defects and repairs

| Baseline observation | Repair / regression |
|---|---|
| Acknowledgement integer 1 accepted a lesson as RECORDED | Strict boolean acknowledgement; non-boolean input rejected |
| OpenAI input 100, output 20, total 1 yielded total 1 | Reject inconsistent totals; unknown usage blocks additional tool work |
| Status containing newline could inject a new note metadata key; invalid job digest accepted | Validate status and digest before rendering, reject malformed metadata |
| JSON 1e309 became infinity | Reject nonfinite JSON numbers, including overflowing exponent notation |

Two additional defensive improvements: bound direct canonical frozen inputs
and encode output before exclusive creation (invalid Unicode cannot leave an
empty file). Duplicate fixture validation during explicit approval was removed;
the existing approval gate still checks its fixtures.

## Actual hierarchy

Project-Aware-Agent governs project scope, editing, validation and release,
rather than each mathematical proof step. Within a mathematical mission:

1. Operator preserves the original question and pins canonical manifest digest.
   Evidence, if required, is pinned separately. A verified digest is integrity
   evidence, not authenticated identity or semantic equivalence.
2. Harness freezes inputs, classifies the job, selects a route and records the
   council plan. The seven council roles are a plan; they are not seven live
   independently running agents.
3. Exactly one branch executes:
   - **typed**: allowlisted typed calculation and independent certificate where
     available. Skill suggestions are recorded, not loaded for this branch.
   - **logic**: Math Logician checks the encoded proof, finite witness or
     propositional truth table against the frozen task. Rejected proof remains
     rejected even when a separate truth-table check establishes entailment.
   - **agent_fixture**: existing bounded agent runtime, selected skill text,
     fixed synthetic model transport, typed request/answer binding, scoped
     certificate and advisory proof review. No network or model invocation.
     Optional reviewed lessons require an independently pinned input.
4. Release gate records actual evidence status, never a global proof claim.
   Unknown usage, mismatched digest/job/answer, inadequate evidence, or
   inconclusive advisory review prevent successful release.
5. Explicit export creates a new JSON or vault Markdown evidence view. It never
   promotes a lesson or updates mathematical rules. Reviewed memory is a
   separate human-acknowledged, fixture-checked gate.

Receipt stages: INTAKE_LOCKED → COUNCIL_PLANNED → selected actual branch →
RELEASE_GATE. See math-harness/workflow.py and paired examples.

## Results

| Suite | Tests discovered | Passed | Skipped | Failed |
|---|---:|---:|---:|---:|
| math-agent | 151 | 151 | 0 | 0 |
| math-logician | 71 | 71 | 0 | 0 |
| project-aware-agent | 96 | 90 | 6 | 0 |
| math-harness | 51 | 51 | 0 | 0 |
| Total | 369 | 363 | 6 | 0 |

35 new regression tests (6 usage + 29 workflow). Standalone skill validation
also passed. Six environment-dependent optional checks remain skipped; see
hierarchy-regression.log for exact test labels/reasons. The evidence is from
local deterministic calculations and authored synthetic traces, not a measured
live-model improvement. Test logs are adjacent.

## Document

31 pages and numbered chapters, 107 consecutively ordered references, 358 PDF
links. New chapter 31 documents the validated hierarchy, fixes, and limits.
The 23 identical pages were checked by pixel comparison against the predecessor;
the eight changed/new pages were visually inspected. Two XeLaTeX builds of the
document and two of an independently extracted document kit succeeded. The
clean rebuild has identical page pixels, extracted texts, link destinations,
and bookmarks. Existing math font substitution (at most 0.5 pt) remains;
no missing glyphs, overfull boxes or unresolved citations in the final log.
The bundled Noto fonts are embedded. The original source references were
preserved, not independently re-researched in this audit.

## Open limitations

No live model or four-condition benchmark; no actual OCR, Obsidian/MathLive
installation or general Lean execution; no upstream Rust audit. The workflow
is not an OS sandbox, cryptographically signed audit log, or autonomous
mathematical proof system. The review was performed sequentially by the same
assistant rather than an independent human reviewer. Existing untested paths
and optional checks may still contain defects.
