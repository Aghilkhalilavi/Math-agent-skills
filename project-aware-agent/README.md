# Project-aware agent 3.1.0

Read SKILL.md first. Extract the ZIP preserving relative paths; install/import as a skill only on hosts supporting this format. Python 3.10+ and requirements-core.txt are needed for the ledger. Run `bash tests/run-skill-smoke-test.sh` and `python -m unittest discover -s tests -v`. No automatic installation.

Default Persian math template: assets/templates/math-education-template/. Copy the whole directory; edit config/settings.tex and config/metadata.tex; run its scripts/build.sh. See its README.md and references/math-visual-design.md. Bundled XB Niloofar OFL fonts are required; no silent substitution. Current operational tools are under scripts/. This curated export excludes historical templates, alternative scripts, archived manuals and old QA reports.

Mandatory 20-section Persian exam protocol: references/exam-specialist.md. 

Instruction release 2.6.3 keeps ledger/schema and math template at 2.5.0 intentionally. Evaluate activation with evals/trigger_queries.json and output quality with evals/evals.json in fresh client sessions; fixture labels are expectations, not measured activation scores.

Mathematical research assurance: references/math-research-assurance.md and scripts/audit_math_evidence.py provide a scoped structural dependency diagnostic and practical proof, counterexample, certification and controlled evaluation workflow. The helper is not a proof engine; no new dependencies or automatic external installs.

Teaching assurance: references/math-teaching-assurance.md sets scope-sensitive learner calibration, mathematical example checks, semantic figure verification and separate tutoring-quality evaluation; three additional synthetic cases are fixture definitions, not measured scores.

Concept prerequisite audits and validated computational tool contracts now distinguish learning order, proof dependency, and model uncertainty.

Open-problem workflow: scripts/audit_research_run.py checks the structure of reported attempts, token lower bounds, declared budget and potential repeated routes. It cannot enforce runtime costs, authenticate usage, or verify a proof. See references/math-research-assurance.md.

2.7.0: on-demand `references/math-experience-and-geometry.md`; exact implicit-curve and graph-geometry certificates in `scripts/verify_exact_certificate.py`. The companion math-agent, when supplied, includes a read-only lesson fixture evaluator. No automatic skill mutation or training.

3.0.0: load math-runtime-core.md and one domain section only when the multi-model workflow is relevant. The companion math-agent/ implements four provider protocols, opt-in execution, local MCP, budget tracking and a four-condition benchmark. Nothing is installed or trained automatically. See the package QA for limitations.

3.1.0: see references/math-runtime-workflow.md for composite skill roles, explicit reviewed memory, book/claim/option inventory, and bounded Lean template verification. Host must supply actual evidence and approved tools.

### 3.2 proof workflow
Load `references/math-proof-workflow.md` only for relevant proofs. Use the same-model critique as a diagnostic, not formal validation. The companion router and approval catalog are versioned, no automatic learning or live accuracy claim.

### Evidence gates
Compact routing, explicit typed-output binding, evidence-aware proof review and strict benchmark identities are included. See the combined package QA; fixture results are not live-model outcomes.
