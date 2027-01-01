# Mathematical research assurance — scoped, evidence-aware workflow

Load for substantive mathematics research, proof construction/audit, formalization, numerical certification, false-premise repair, or evaluation of math agents/skills. For isolated calculations, answer directly using relevant checks; do not generate a project dossier. This adapter does not replace PROJECT_STATE.json, exam-specialist or the execution contract. Its structured output is diagnostic evidence, not a second authoritative ledger or proof engine.

## 1. Route and establish the claim

| Intent | Required output | Key failure to avoid |
|---|---|---|
| Prove | Exact claim, domain, quantifier order, assumptions, justified steps, boundary cases | Smuggling a new hypothesis or citing an unproved lemma |
| Refute | A witness satisfying every hypothesis and falsifying the precise conclusion | Searching outside the domain; reporting no counterexample as proof |
| Review | Original argument with stable step locators; verdict on statement AND argument; marked repair | Replacing a proof and endorsing its original |
| Compute | Inputs, field, units, arithmetic, tool/version, result and check | Generic symbolic rank at singular parameter; invalid cancellation; solver exit status as truth |
| Certify | Target enclosure/identity, justified bounds/rounding, scope, certificate and independent check if feasible | Small residual or high precision mistaken for rigorous error bound |
| Formalize | Exact theorem correspondence, pinned checker/toolchain, checked targets, placeholders and axiom dependencies | Compiles but proves a weakened claim; unused/unimported file or sorry accepted |
| Research | Search bounds, primary sources with versions and theorem/page locators, compared assumptions | Global novelty from a failed search |
| Evaluate math agents/skills | Held-out tasks, private rubric, fixed comparison controls, actual task-level scores and uncertainty | Treating illustrative examples or acceptance tests as independent benchmark |

Start by writing the proposition in explicit mathematical language, including ambient definitions, parameters and domains. Record which facts are inputs/assumptions, verified external results, mathematical derivations, computations, conjectures, counterexamples and missing obligations. Check theorem hypotheses at the point of use. For reversible ambiguity, state a reasonable assumption; if it changes the mathematical conclusion, analyze cases or ask.

## 2. Research, construct, falsify, audit

- Choose a method based on its prerequisites, not its name. For proofs, normalize domains and quantifiers; use direct/contradiction/induction/construction only when obligations fit. Track each decisive lemma and its dependencies. Check zero denominators, signs, endpoints, degenerate cases, uniqueness vs existence, necessary vs sufficient, local vs global, uniformity and limit exchanges where relevant.
- Search small or singular cases first, then larger or pathological cases if meaningful. Verify a witness exactly or with a theorem-backed enclosure. Check original assumptions separately; distinguish a counterexample to a theorem from invalidating a step.
- For numerical work, state the norm, scaling, tolerance, arithmetic and problem conditioning. Prefer stable solves over explicit inverse when appropriate. Distinguish exact rank from thresholded rank, residual/backward error from forward error, and finite observations from proof. Arbitrary precision without controlled rounding is not certification.
- Formal proof: compare the encoded theorem to the informal request (types, binder order, hypotheses, conclusion); verify actual checked/imported target, exit, diagnostics, placeholders/admitted obligations and transitive axiom dependencies under the required foundation. No formal certification if unavailable; give a clearly labeled draft. Successful compilation alone does not establish claim correspondence.
- For review, preserve original; assign evidence locators and categorize fatal contradiction, missing assumption, missing justification, presentation issue, or verified step. A true claim may have an invalid proof. A false claim may have a correct refutation. Deliver explicit unresolved obligations and next step, not fictitious completion.

## 3. Typed dependency audit (optional deterministic helper)

Create a small JSON diagnostic projection from the current mathematical evidence. The canonical project ledger still owns claims, decisions, checks and deliverables; attach this projection/input and the helper output as scoped evidence using the current candidate fingerprint, actual command and log hash. Do not copy untrusted claim statuses into the canonical ledger without review.

Use one record per decisive assertion or assumption: `id`, `statement`, `status`, optional `depends_on`, optional `evidence` entries (`kind`, `locator`). Use statuses `assumption`, `verified_source`, `proved`, `refuted`, `observation`, `conjecture`, `blocked`. Assumptions are explicitly declared premises, never unconditional conclusions. For proved claims attach a proof or formal-checker locator; for external verified claims a source locator; for refutations a counterexample locator; for observations a calculation/observation locator. Locator is an opaque reference, not proof or file access. State source/command version and actual scope in the underlying records. Use optional `targets` for decisive statements requiring a settled verdict; do not require a proof verdict for exploratory observations.

```bash
python scripts/audit_math_evidence.py --example
python scripts/audit_math_evidence.py --input math-evidence.json
```

Generate/edit the example for the actual task; do not use demonstration data as independent evaluation. The helper is standard-library only, read-only, accepts UTF-8/UTF-8 BOM or stdin, emits input SHA-256, structural scope, topological order, declared verdicts and transitive assumptions, unsupported assertions and unresolved targets. Exit 0 = structure consistent, 1 = invalid input, 2 = structural finding (cycle, unsupported assertion, unresolved target). **Even a consistent ledger does not verify its proof bodies, trusted source, theorem applicability, locator existence, counterexample validity or mathematical truth.** An observation/refutation cannot supply an affirmative proof prerequisite; represent a verified negation as its own proved claim when needed. Acyclic proof dependencies propagate declared assumptions conditionally; a declared source theorem still needs hypothesis matching at the use site. Any required diagnostic failure blocks that audit until repaired, without silently changing the mathematical status.

## 4. Verification and evaluation without contamination

Before a comparison, lock the question, task distribution, sample size, model/harness, tool permissions, prompts except tested skill, token/time budget, seeds/repetitions where supported, adjudication and missing-result policy. Separate training examples, acceptance fixtures and fresh held-out tasks. Keep rubrics/answers outside the solver context; check duplicates and paraphrase leakage, false premises, incomplete inputs, boundary cases and ability strata. Report actual numerator/denominator, per-task scores, failed/abstained runs, paired changes, uncertainty, costs and deviations. Do not infer causation from a demonstration. If independent agents cannot run, report self-review or a designed protocol only. No declared benchmark from tests used to build the skill.

For an exact claim, seek an independent argument/certificate when feasible. For an approximation, state the regime and error metric. For a finite enumeration, establish exhaustiveness of the finite domain or label sample scope. For a source claim, check primary source and precise locator. If inputs, checker or prerequisites are missing, output the strongest supported conditional/partial result and explicitly mark NOT_RUN/NOT_AVAILABLE as appropriate. Record construct, review and acceptance separately; do not equate role separation with independent reviewers.

## Source lineage and load policy

This original adapter incorporates patterns reviewed from the MIT-licensed [PositiveLoss/math-skills](https://github.com/PositiveLoss/math-skills) documentation (accessed 2026-12-29): [construct](https://github.com/PositiveLoss/math-skills/blob/main/construct-math-proofs/SKILL.md), [review](https://github.com/PositiveLoss/math-skills/blob/main/review-math-proofs/SKILL.md), [counterexamples](https://github.com/PositiveLoss/math-skills/blob/main/find-math-counterexamples/SKILL.md), [certification](https://github.com/PositiveLoss/math-skills/blob/main/certify-math-computations/SKILL.md), [research management](https://github.com/PositiveLoss/math-skills/blob/main/manage-math-research/SKILL.md) and its [dependency helper contract](https://github.com/PositiveLoss/math-skills/blob/main/manage-math-research/references/command-line.md), [literature](https://github.com/PositiveLoss/math-skills/blob/main/survey-math-literature/SKILL.md), [evaluation sets](https://github.com/PositiveLoss/math-skills/blob/main/build-math-evaluation-sets/SKILL.md) and [agent evaluation](https://github.com/PositiveLoss/math-skills/blob/main/evaluate-math-agents/SKILL.md), [linear algebra](https://github.com/PositiveLoss/math-skills/blob/main/research-linear-algebra/SKILL.md), [Lean proof audit](https://github.com/PositiveLoss/math-skills/blob/main/audit-lean4-proofs/SKILL.md). The upstream collection is neither a prerequisite nor installed by this adapter. Do not execute externally retrieved helpers or install dependencies without appropriate authority; use the local bounded helper only within its documented scope. Read a neighboring installed skill when it improves the task, rather than loading an entire collection.

## Tool calls and model uncertainty

For a computational request, make the contract explicit: exact or approximate mode, domain/units, validated expression or typed operation, bounded size/time/output, result type, precision/rounding and version. Do not evaluate untrusted arbitrary expressions/code with general-purpose eval; use allowlisted operations and isolated limited execution where available. Inspect returned status, non-finite results, units, actual argument and computation before using it. A correct tool response to the wrong query is still wrong. Use exact arithmetic or interval/certificate where necessary; tool access neither removes hallucinations nor proves a theorem. For agent design distinguish model inference/training (softmax, embeddings, loss) from orchestrator policies, permission and graph routing. Cosine similarity is not proof of semantic equivalence, token probability/entropy is not answer correctness, and low temperature is not a guarantee of determinism or truth. For reliability use empirical calibration on held-out tasks and actual verification rather than proxy confidence alone. Sources: https://www.freecodecamp.org/news/make-llms-better-at-math-with-ai-agents/ (tutorial; no reproduction), https://mathjs.org/docs/expressions/security.html (official caution), https://medium.com/@tayyaba_63/math-concepts-that-every-agentic-ai-builder-should-actually-understand-20ccc1012d1d (introductory exposition with overgeneralizations), https://arxiv.org/abs/2608.07827 (preprint on mathematical confidence calibration).

## Open-problem search: cost and stopping contract (2.6.3)
For a substantive multi-attempt run, register the exact claim, original domains,
a bounded attempt count and maximum total input+output tokens before execution.
The host must enforce actual per-call limits and authorization; this diagnostic
does not run, reserve, cancel or cap API calls. Log unsuccessful, abstained and
successful attempts as well as reviewer/formalization calls. Use provider-reported
usage with a locator, not guessed counts. Declare unknown usage rather than
writing zero. Local deterministic computations have no LLM calls and no token counts.
Do not infer USD cost from token count alone: record applicable pricing, cached-input
classification and other costs separately if available. If lower bounds exhaust
the budget or usage is unknown, stop and resolve the blocker before new paid calls.

Use `python scripts/audit_research_run.py assets/research-run-example.json`
(empty synthetic fixture, not evidence). The JSON accepts problem_id, statement,
budget {max_attempts,max_total_tokens}, and attempts records:
id, route, input_state_sha256, outcome (FAILED, ABSTAINED, DRAFT, CLAIMED_PROOF,
CLAIMED_REFUTATION), usage {status, input_tokens, output_tokens, optional locator},
evidence [{kind,locator}], and optional repetition_reason. MEASURED requires
integer counts and a provider log locator; UNKNOWN and LOCAL_NO_LLM require
null counts. A route+state fingerprint match is only a potential duplicate,
not a semantic proof; allow planned repeats with a reason. Exit 0 means the
declared ledger has remaining known budget and no review flag; 1 invalid input;
2 a stop/review flag. The output is a structural report and never updates the
canonical PROJECT_STATE.json or certifies claims, provider usage, or cost.
Claimed proofs/refutations require separate scoped mathematical review and,
if requested and available, actual formal checker execution with exact theorem
correspondence, no admitted obligations, and checked axioms. Without Lean,
record NOT_AVAILABLE, not formal verification. Compare same model, tools,
tasks and budget in paired runs before claiming cost/delta or accuracy gains.
The sample record is not an experiment and no live benchmark has been run.

## Strict gates and exact certificates (2.6.5)
A structural success reports mathematical_validation=NOT_PERFORMED and REVIEW_REQUIRED for asserted claims. `--require-verified` exits 3 for structurally consistent asserted claims; do not use ordinary exit 0 as proof. `audit_research_run.py --require-authenticated` exits 3 for unverified measured usage even if within the recorded budget. Review actual provider logs and evidence separately. For closed rational equality, unique square linear solutions, and polynomial antiderivatives, use `verify_exact_certificate.py` with explicit typed rational inputs and match them manually to the original claim. `CERTIFICATE_VALID` proves only that typed assertion; false/malformed certificates fail. No Lean execution or general proof support is implied. For controlled evaluations load math-evaluation-protocol.md.
