# Math agent: local deterministic demonstration
This adapter routes bounded typed JSON tasks and verifies results with exact methods.
The eight core and three specialized SKILL.md procedures in skills/ are host-neutral instructions,
not independent agents. Copy/import into a supported host only if desired.
No Hermes runtime, API calls, credentials, autonomous LLM, or automatic installs are required.
Python 3.10+ and SymPy 1.14.0 are required. Install requirements explicitly if absent.

From this directory:
```bash
python -m pip install -r requirements.txt
python math_agent.py examples/02-radical.json
python -m unittest discover -s tests -v
python -m tests.extended_check
python math-evaluation.py
python check_brief_examples.py
```
The last script checks the exact two linear-algebra examples in the current PDF.
math-evaluation.py is a deliberately small deterministic comparison, not SkillsBench,
not an LLM benchmark and not a general solver accuracy estimate.

## Supported typed input
Numbers are bounded integers unless otherwise specified; no arbitrary expression strings.
Each object has kind plus its exact required fields. See examples/.
| kind | fields |
|---|---|
| rational_equation | numerator, denominator (descending degree coefficients, degree <= 2), rhs |
| radical_equation | b, c, d for sqrt(x+b)=cx+d |
| range_reciprocal | k > 0 for x^2+k/x^2 |
| parameter_multiple | k for ax=ka |
| nonadjacent_subsets | n, k (0 <= k <= n <= 1000, or impossible case) |
| prime_conjecture | coefficients, limit (0..10000) |
| change_basis | basis (2–6 integer column vectors), vector (standard coordinates, matching dimension); entries in [-1000,1000] |

VERIFIED means a supported exact route ran; REFUTED means a counterexample was
found. UNRESOLVED / UNSUPPORTED are not solutions. A passing result is not a
general proof checker. Run in an authorized working directory and inspect input
before use. For all other mathematical tasks use a valid argument or report the
limitation. In particular these scripts do not reproduce the published SkillsBench experiment.

## Exact basis change
```bash
python math_agent.py examples/09-change-basis.json
```
The list basis contains vectors, not matrix rows: they become columns of P.
Solve Pc=v, reject a singular basis, and check exact reconstruction. The result
contains rational coordinates encoded as strings. For the teaching example,
c = (3,1). The `skills` output is a set of procedure labels, not evidence that
SKILL.md files were loaded. `skill_runtime=NOT_LOADED_LOCAL_PROCEDURES` and
`llm_usage.status=NOT_APPLICABLE` are explicit; the adapter has no LLM usage
or measured model token counts. Unsupported open problems remain UNSUPPORTED.

## Exact certificate checks (2.6.5)
Two new typed routes: `linear_system` (square integer matrix 1..6, RHS; singular cases are UNRESOLVED) and `polynomial_integral` (1..12 descending integer coefficients; free integration constant). `change_basis` and both new routes use the adjacent `project-aware-agent/scripts/verify_exact_certificate.py` from this complete package: standard-library Fraction elimination/reconstruction or exact coefficient differentiation, independent of SymPy's solve. Keep both folders together. Other routes explicitly record `independent_certificate.status=NOT_PERFORMED`; symbolic checks and analytical arguments are not independent certification. The verifier checks typed assertions only, not informal theorem correspondence. At 2.6.5 the adapter dispatched nine known routes, not an autonomous model, and does not load SKILL.md at runtime.

## 2.7.0 — exact local differential geometry and feedback tests

Eleven routes total. `implicit_curve` and `graph_geometry` accept exactly `kind`,
`coefficients`, `point`: ten integer coefficients in order
x³, x²y, xy², y³, x², xy, y², x, y, 1, plus an integer point [x,y], all in ±1000.
`implicit_curve`: membership, exact gradient, and a tangent vector only at a
regular point. A critical point returns `UNRESOLVED` even when its value/gradient
certificate is valid. `graph_geometry`: height, gradient, Hessian, induced metric,
Gaussian curvature of a polynomial graph in Euclidean R³; independent Fraction
certificate checks every value. No arbitrary manifold or proof solver.

```bash
python math_agent.py examples/12-implicit-curve.json
python math_agent.py examples/13-graph-curvature.json
python lesson_review.py examples/14-lesson-review.json
python -m unittest discover -s tests -v
```

The lesson evaluator receives author-defined training jobs, >=2 fresh and >=1
regression cases with expected status, exact typed answer and independent
certificate status (null if absent). At most 12 scored cases, exact job hashes
must be distinct across groups. Exit 0: READY_FOR_HUMAN_REVIEW; 3: REVISE;
2: invalid input. It never writes to the skill, applies rule prose to a model,
authenticates human approval, or trains weights. These are development fixtures,
not blind holdout or proof of improved LLM accuracy. The user can give corrected
math and a counterexample; use the companion skill's on-demand protocol to
review and version a rule after testing new examples. No actual token charges.

## 3.0.0 — optional model runtime

The earlier deterministic adapter remains usable without an LLM. Four native HTTP adapters use explicit model IDs: OpenAI Responses, Anthropic Messages, Gemini generateContent and a local Ollama daemon. These are adapters, not installations of the vendor SDKs. Set credentials in your environment, never in the prompt or source. Example (requires explicit network and cloud cost authorization; replace MODEL with an available model ID):
```bash
python agent_runtime.py "Explain change of basis" --provider openai --model MODEL --condition agent_skill --allow-network --allow-paid --output result.json
python agent_runtime.py "Compute curvature" --provider ollama --model MODEL --allow-network --max-calls 3
```
For Ollama configure the daemon to disable cloud models, set OLLAMA_NO_CLOUD=1, and install the chosen model separately. Client acknowledgment alone does not prove daemon configuration. Anthropic uses ANTHROPIC_API_KEY; Gemini uses GEMINI_API_KEY (or GOOGLE_API_KEY); OpenAI uses OPENAI_API_KEY. No hidden fallback. Do not send sensitive questions without authorization. Provider retention policies apply. No credentials were available in the development environment.

The runtime enforces bounded calls and typed operations, a wall-clock check with per-request timeout, and reported token limits after a call. It cannot pre-guarantee exact spend, input token counts or a hard wall-clock cutoff during execution. Unknown usage stops further calls. No price inference: actual billed cost is null. A tool certificate applies only to its typed inputs; free-form text is ANSWER_UNVERIFIED. Attempt records are written only when explicit --output is given, with exclusive create. Review logs before sharing. A reviewed lesson proposal remains manual and cannot change the skill automatically.

Local MCP (optional SDK; install only when authorized):
```bash
python -m pip install -r requirements-optional.txt
python mcp_server.py
```
Use stdio configuration in a trusted MCP host, e.g. Hermes; point its executable to your Python and args to the absolute mcp_server.py path. It exposes math_routes and solve_math; no shell, arbitrary expressions or filesystem access. The model loop invokes the same typed Python dispatcher directly, not a remote MCP client. Other MCP servers and SDKs are not integrated. For the fixed reviewed Lean example only: python lean_review.py --lean /absolute/path/to/lean. Arbitrary generated Lean and Mathlib are not executed; Lean availability was absent locally.

Evaluation:
```bash
python benchmark.py --plan
python benchmark.py --run --provider openai --model MODEL --allow-network --allow-paid --global-calls 128 --global-tokens 250000 --global-seconds 3600 --output benchmark.jsonl
python benchmark.py --grade benchmark.jsonl
```
The 32 authored tasks are a development panel, not a blind independent holdout; expected answers are separated from prompts. Use four equal-budget conditions, fixed model and randomized order; repeat with independently authored hidden tasks and blinded proof graders before drawing conclusions. A global cap may stop early; the 128 calls example allows only one average call per cell and can leave cells unobserved, which the grader reports as incomplete. An agent arm bundles tools and orchestration. Fixture transport cannot be graded as model performance. Actual billed cost and blind human proof evaluation remain external.
Optional explicit replay memory: add `--experience result.json` for exactly the same question and version. Only validated-shape hashes of failed/unsupported typed requests are loaded, not prior text or instructions. The record is user-supplied (not authenticated); remove the flag to retry deliberately. New successful rules still require reviewed lesson fixtures and approval.

## 3.1.0 — coordinated skills, reviewed reminders and book review

The four provider transports and typed solver remain unchanged. The bounded router now selects up to three domain procedures plus actual role SKILL.md bodies: parse, solve, verify, report; research/source and exam/book roles when relevant. The source procedure follows independent solution. Each run records selected_domains, selected_skills, skill hash and character count; model/agent conditions without skill do not load these procedures. Keyword matching is deterministic, not semantic classification; use --domain when needed. A richer multi-skill prompt can be longer; actual token savings and accuracy are unmeasured.

Example: question "برای دانشجو تغییر پایه را توضیح بده" selects teaching + linear; "اثبات قضیه مقدار منظم برای منیفلد" selects proof + geometry. Exam and book procedures are packaged, not independent processes or automatic web/PDF access. A user must provide the actual cited files and, in a capable host, authorize search/build/edit.

Cross-question reminder (explicit review and fixed catalog; currently one rule for regular level sets):
    python reviewed_memory.py examples/14-lesson-review.json --output reviewed-lesson.json --acknowledge-review
    python agent_runtime.py "Explain regular level curves" --provider openai --model MODEL --allow-network --allow-paid --lesson-store reviewed-lesson.json --output run.json
Review fixture meaning and approval before using the flag. The reminder rechecks independent typed certificate fixtures and scope before retrieving fixed catalog text. The record is not authenticated; it does not train a model or verify an open proof. The previous same-question --experience record (3.0/3.1) remains supported.

Book coverage (optional PyMuPDF from requirements-optional.txt):
    python book_audit.py inventory --pdf book.pdf --tex book.tex --output-dir book-review
    python book_audit.py review --pdf book.pdf --tex book.tex --manifest book-review/manifest.json --records book-review/review-template.json --output coverage.json
First command renders every page (bounded to 500 pages and 200M aggregate pixels; split explicitly if needed, not silently truncated) and emits page text and a blank tracker. Edit a copy of review-template.json with actual page/claim/question IDs and independent question_option_index, complete question statements, each option's original text and verdict/reason, official key status/options/locator, defect and disposition; claim statements/kind/evidence. Page visual/math/question_inventory fields need real review observations, and note field must describe them. The second command reports structural declared coverage; missing indexed questions/options/claims, changed input/renders and incomplete declarations block completion. Official-key UNAVAILABLE remains a disclosed limitation, not authenticated. The actual corpus denominator and mathematical correctness need a qualified reviewer; no OCR, automatic source retrieval, edition identity, proof checking, or book editing. Only the supplied TEX entry file is hashed; include trees require separate host review. Keep reports outside the book.

Lean check: supply a JSON claim file such as {"op":"sub","a":7,"b":2,"result":5} to lean_review.py --claim claim.json --lean /absolute/path/to/lean. Supported operations: add/sub/mul, bounded signed integers. False claims are refuted by exact arithmetic without invoking Lean. True claims need a trusted installed Lean binary; result checks fixed/template source, exit and axiom report. No unrestricted model-generated Lean or Mathlib, no auto installation. No live Lean binary was available in development.

The 32-task four-arm benchmark is now version-bound to 3.1, so a prior runtime log cannot be silently graded as a 3.1 result; tasks remain the existing development panel, not a new held-out study.

Preview routing without any model/API:
    python skill_router.py "برای دانشجو تغییر پایه را توضیح بده"
No token cost or proof score is inferred from the character count.

## 3.2.0 — targeted proof procedures and bounded review

Three supplementary SKILL.md files (logic-chain audit, counterexample, proof
repair) are selected only on relevant keywords; basic roles are unchanged.
`supplemental_skills` records the new selection. The opt-in reviewer is a separate
call to the same requested model; both agent conditions support it. The skill
condition adds the specialized instructions, the plain agent uses the minimal
generic critique/repair prompt. The 32-task benchmark leaves review off by
default (version-bound 3.2); no new efficacy claim.

```bash
python skill_router.py "اصلاح اثبات ناقص و مثال نقض"
# Set credentials explicitly; only authorize external calls/cost if desired:
python agent_runtime.py "Review proof: ..." --provider openai --model MODEL --condition agent_skill --proof-review --allow-network --allow-paid --max-calls 4 --output review.json
```

Draft -> strict JSON critique -> optional single repair -> critique again.
All calls share max_calls, token and time controls; no tools in review/repair.
A draft can remain unrepaired, or a revision unaudited, if the budget runs out.
The original draft (bounded), hashes, findings and phase-specific usage are
recorded. Malformed findings, extra tool requests, unknown usage and provider
failure stop review; do not treat no-issue verdict as a proof. Final text
always remains ANSWER_UNVERIFIED. The API does not independently check the
mathematical proof, compare model identity beyond requested provider/model,
or provide Lean tools. Review may cost more tokens.

Second approved rule: change-of-basis coordinates (column convention,
invertibility and exact reconstruction). Before approval inspect the separate
fresh and regression fixtures; their independent exact certificates check only
typed assertions.
```bash
python lesson_review.py examples/15-basis-lesson.json
python reviewed_memory.py examples/15-basis-lesson.json --output basis-approval.json --acknowledge-review
```
Only an explicit operator acknowledgment writes a fixed-rule record. The
3.1 geometry rule remains compatible. No untrusted fixture prose is loaded,
no automatic skill changes, no model training.

### Current evidence gate and hard geometry comparison
`--require-binding` is opt-in in agent arms. The provider sees binding_call_id; the final JSON must contain exactly tool_call_id and the complete typed answer from a certified tool result. Invalid/missing bindings block; matching outputs remain ANSWER_UNVERIFIED. The audit receives actual bounded tool records; old or generic failures are not permanent blacklists.

`python examples/hard_geometry_comparison.py` runs real local SymPy/Fraction verification and a deliberate fault injection in all four conditions, using fixture transport (not live provider output). The wrong curvature 11/6 is blocked in both agent arms with strict binding, while the reference is 11/36. No token, billing, latency or accuracy claim about live models.

### Independent offline logical adjudication

From the math-agent directory, use the bundled sibling `math-logician` (no
provider, API key, network, or model tokens):

```bash
python agent_runtime.py logic --task ../math-logician/references/quantifier-task.json --countermodel ../math-logician/references/quantifier-model.json
python agent_runtime.py logic --task ../math-logician/references/quantifier-task.json --search-domain 2
python agent_runtime.py logic --task ../math-logician/references/example.json --certificate ../math-logician/references/example-proof.json
```

The operator freezes the formal task independently before receiving evidence.
The model may propose a proof or a finite witness, but the normal API loop has
no authority to select/replace the trusted task or invoke this local judge.
Read the JSON verdict: exit 2 includes both a concrete countermodel and
unresolved search. A rejected proof is not a refutation. Only the exact
encoded classical first-order sequent is checked, not the original
mathematical statement or undisclosed theorem hypotheses. No finite search
failure implies validity; domain semantics and verified Lean integration
remain separate. This offline mode is also available as `python logic_review.py`.


### Authority and release gates

The operator fixes the question, permissions and budgets. Project-Aware-Agent
plans project work; the Math Agent runtime selects bounded instructions and
allowlisted tools. Leaf skills do not execute independently. Math Logician
is an offline checker invoked separately by the caller, not a provider tool.
The assistant review is advisory and not independent.

* --trusted-job FILE freezes a caller-supplied typed JSON job and implies
  --require-binding. Different input is rejected before dispatch. Review
  natural-language/typed correspondence separately.
* --proof-review blocks release after a valid material finding until a
  revised answer completes a finding-free re-audit. Incomplete initial review
  without known material findings is diagnostic unless strict review is required.
* --require-proof-review also blocks absent, uncertain or invalid review.
  A finding-free audit never upgrades ANSWER_UNVERIFIED to a proof.
* logic --expected-task-sha256 DIGEST checks an independently pinned exact
  encoded task digest before any proof or semantic verdict. Do not derive
  the expected digest from the solver replacement task.

See ../qa/hierarchy-checks.json and ../qa/similar-projects.md.


### Complex proof chains (offline operator only)

Use agent_runtime.py logic blueprint plan --blueprint FILE for an exact
closed first-order dependency graph. Review and independently pin the returned
digest before accepting certificates. Then use logic blueprint check --blueprint
FILE --certificates FILE --expected-blueprint-sha256 DIGEST. The checker blocks
dependent nodes if a prerequisite is missing or rejected, and reports the
first blocked frontier. No provider can invoke this operator path. See
../math-logician/references/blueprint-format.md and the bundled examples.
This is a checked certificate chain under declared assumptions, not proof
search, automatic formalization, or model training.


### Seven-role council (opt-in)

Preview locally with python agent_runtime.py council-plan "question".
Use --council with the agent_skill condition for strict skeptical review of
noncompact requests; ordinary one-operation arithmetic skips extra audit by
default. The seven roles are responsibilities, not seven model instances.
Optionally configure both --reviewer-provider and --reviewer-model for a
separate requested reviewer. Authorize both providers' disclosure and costs
explicitly with the existing connection flags. Repair uses the solver, critique
and re-audit use the reviewer; audit/repair cannot call tools. All calls share
the original budget, and the reviewer cannot override a frozen typed job.
A failed or uncertain required audit stops release; a finding-free one only
permits ANSWER_UNVERIFIED. The logic/blueprint commands remain separate operator
actions. See ../project-aware-agent/references/math-council-workflow.md.

## Prospective 32-cell feasibility pilot (plan only)
`benchmark.py --plan` remains the 32-task development panel / 128 planned cells.
It cannot run a predefined first-10/15 subset and stopping early is not a complete
paired comparison. For the fresh pilot, the operator must create exactly four
task descriptors (one each: calculation, multistep, proof, refutation), with
`id`, `question`, `domain`, `category`, `grading` (exact/human). Store the
rubric separately, never in the solver prompt. Generate a SHA-bound order:

    python pilot_plan.py --tasks /path/to/fresh-tasks.json --rubric-sha256 <64-lowercase-hex-digits> --seed 300

The output is `PLANNED_NOT_RUN`, four conditions × two repeats = 32 cells,
with exact normalized question overlap checks, not a proof of independence.
No model/provider/network calls and no result file are produced. This is a
plan-generation utility, **not** a pilot runner or grader; the fixed development
benchmark does not accept its schedule. A human must freeze the held-out panel,
choose and authorize model and budget, implement/validate execution and
repeat-aware grading before a live test. The tests use artificial planner
descriptors, not research tasks.
