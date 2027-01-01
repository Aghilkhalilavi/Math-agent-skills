# Domain-aware validation

Select profiles relevant to task, combine only where justified. The ledger records checks and observed outputs; the model/human must design domain tests and reason about content. Built-in `domain` subcommand provides three bounded deterministic checks, not a universal proof engine. Other adapters are host-dependent, never claim they ran if unavailable.

| Domain | Required reasoning and test candidates | Limit |
|---|---|---|
| Mathematics | definitions, quantifiers, hypotheses, necessary/sufficient conditions, edge cases, proof steps, counterexamples; exact rational calculation (`domain ... rational_equal --values 1/2 0.5`), symbolic check if tool exists | a finite example or equality is not a general proof |
| Engineering | dimensions, units, tolerances, material assumptions, boundary conditions, safety factors, governing standards/version, independent calculation | no design safety certification; qualified review as appropriate |
| Software | language parse (`python_syntax --path code.py` for Python), type/logic, unit/integration, dependency/security review, failure modes, performance | syntax pass is not functional or security pass; trusted test execution only |
| Data | CSV shape (`csv_shape --path data.csv`), missingness, provenance, duplicates, types, denominators, bias, leakage, uncertainty, statistics, reproducibility | shape pass does not validate inference or sampling |
| Research | methodology, study design, evidence/claim support, retractions, source access, contradictions, effect sizes and limitations | metadata/abstract not full content; distinguish correlation and causation |
| Education | audience/level, objectives, sequence, explanation, examples/exercises, assessment and coverage | pedagogical usefulness requires content review, not length |
| Humanities | source/edition, quotation and translation fidelity, historical context, interpretations and competing perspectives | interpretive judgments are not deterministic tests |
| Design | hierarchy, contrast, readable type, layout, actual text/labels/data, RTL, print, accessibility, clipping/overlap | generated image is not verified; inspect output |
| Sensitive | applicable legal/professional standards, safety, privacy and limitations, necessary expert review | do not certify beyond actual authority or access |
| LaTeX | actual engine/class/backend, dependencies, citations, math, build, log, visual QA, XB Niloofar for Persian educational work | compile ≠ scientific or visual correctness |

For important claims identify definitions, assumptions, scope, conditions, exceptions, edge cases, counterexample, internal consistency, computation, derivation and evidence strength. Seek alternate proof/check or authoritative independent evidence when practical. Record the actual method and limitations. In high-risk areas use explicit human gates; no automatic signoff. Domain checks do not silently activate on irrelevant projects. Prefer structured chart data and controlled generation for exact figures; validate labels and numbers against data. Never take image-generation text accuracy for granted.

For substantive mathematics tasks load `math-research-assurance.md` from this reference directory before selecting checks. Use its explicit proof/refutation, numerical, formal and evaluation pathways. A dependency audit is a structural diagnostic; review actual evidence and theorem applicability separately.

For mathematical learning and educational artifacts, also use `math-teaching-assurance.md`: validate explanation steps and mathematical figure semantics separately from appearance, and do not infer learning gains from assertion/style scores.
