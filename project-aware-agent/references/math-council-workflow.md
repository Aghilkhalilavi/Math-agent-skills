# شورای تخصصی ریاضیات — Math Council

The seven roles below are capabilities and responsibilities, not seven running models,
not a recruitment of the referenced researchers, and not seven automatic calls.
The user/operator fixes the task, model permissions, assumptions and budget.
Project-Aware-Agent coordinates the project. The companion API exposes opt-in council
policy using the existing solver, selected skills, and review gate.

| Role | Responsibility / authority | Actual implementation |
|---|---|---|
| Prompt engineer | Preserve exact question, output constraints and input trust; no silent rewrite | existing parse; council plan hashes exact question |
| Agent architect | Choose bounded execution, no fallback or tool outside allowlist | existing runtime Budget, dispatch, trace |
| Skill architect | Select only relevant skills; avoid repeated prompt context | existing skill_router and local plan |
| Research mathematician | Solve or repair, state assumptions and unknowns | solver model; tools only during solve |
| Mathematical logician | Check frozen first-order sequent or blueprint; cannot change premises/goal | explicit operator-only logic path; not called implicitly |
| Formal verifier | Inspect exact computational witness or separately authorized formal evidence | typed certificates; operator-only checker; no general Lean runtime |
| Skeptical reviewer | Inspect the exact candidate and evidence, first material gap, counterexample, hypotheses; no stylistic veto | fixed skeptical review SKILL, bounded audit/reaudit, release gate |

For a complex problem, use the local preview:
    python agent_runtime.py council-plan "Prove or refute: ..."

Run from math-agent/. No provider is constructed by preview. It reports PLAN_ONLY,
not actual role execution. In the existing agent_skill condition opt in to --council:
    python agent_runtime.py "..." --provider openai --model YOUR_SOLVER --council --allow-network --allow-paid

Noncompact tasks require a completed finding-free skeptical audit or re-audit.
Ordinary one-operation arithmetic recognized by the existing router does not
require an extra audit call unless explicitly requested. A compact recognition is
a heuristic, not a semantic complexity proof. The solver can still request a
bounded supported tool. Use --require-proof-review to require review in compact cases.

An optional reviewer is explicitly selected with both --reviewer-provider and
--reviewer-model; it receives the original question, candidate answer and bounded
relevant tool records. Authorize disclosure to both providers and any actual cost
before calling. The same permissions and aggregate call/tool/token/time budget apply.
No tool calls are permitted in audit/reaudit or repair, no automatic fallback.
A separate requested model/provider does not establish actual independent scientific
review or formal proof. All free-form returned answers remain ANSWER_UNVERIFIED.
Logged requested identities and phases are not authentication of provider internals.
Ollama requires the existing cloud-disabled local acknowledgement. No model downloads.

The operator must invoke Math Logician separately for a faithfully frozen formal
encoding, or the multi-lemma blueprint where appropriate. Do not present a human
or machine verification as performed if it was only planned. A typed certificate
still does not establish correspondence to an informal question unless independently
reviewed. For research, differentiate true statement, valid proof, source authenticity,
novelty, completeness and premise truth. The skeptical reviewer must not reject a
sound proof merely because it uses a different method. An unestablished objection is
uncertainty, not a material error. Repair at most once and re-audit exact revision.
Return blocked status for unresolved material findings or incomplete strict review.

The human owner remains the authority; no role authorizes network, expenses,
installation, publishing, model training, or changing the frozen task.

## Inspiration, not participation
DSPy (Omar Khattab et al.), ReAct (Shunyu Yao et al.), Taylor Dupuy's router/leaf
skills, The-Anh Vu-Le's statement/proof audit, Jeremy Avigad's mathematical logic,
Leonardo de Moura's Lean, Kevin Buzzard's formal mathematics, and Terence Tao's
research-verification discussion. Links in qa/council-design.md. No third-party
role prompts or code copied. Actual results are fixture-based; no live model test
or count of real tokens saved is claimed.
