# Operator-frozen multi-lemma blueprint

Use only for a nontrivial proof that can be represented as closed classical
first-order formulas in the existing judge format. A natural-language proof
plan remains an informal draft. This tool verifies certificate chains, not
paper correspondence, truth of axioms, general proof search, or arbitrary Lean.

The operator writes a JSON object containing exactly:
- premises: up to 16 closed formulas, global assumptions.
- claims: 1–16 entries, each exactly id (judge identifier), goal (closed formula),
  depends_on (distinct existing claim IDs).
- target: one claim ID. Every declared claim must be necessary in the declared
  dependency graph (an ancestor of the target, or the target itself).

The graph must be acyclic. The checker enforces one consistent signature across
all goals and premises. A per-node task has premises equal to the global
premises followed by the goals of its declared dependencies in their listed
order, and goal equal to the current claim. Record the task digest for every
node. A solver cannot supply new premises, modify the graph, or elevate an
unchecked claim into a later task.

From the math-agent directory, run the local operator-only path:

    python agent_runtime.py logic blueprint plan --blueprint ../math-logician/references/blueprint-example.json

Review the encoded statements and dependency graph yourself. Pin the printed
blueprint_sha256 separately before accepting any solver certificate. PLAN_ONLY
is not a proof verdict. Obtain a candidate certificates JSON object keyed by
claim ID. Each value is a judge certificate {task_sha256, proof}; no other fields.

    python agent_runtime.py logic blueprint check --blueprint ../math-logician/references/blueprint-example.json --certificates ../math-logician/references/blueprint-certificates.json --expected-blueprint-sha256 PINNED_DIGEST

Replace PINNED_DIGEST with the independently recorded digest. Do not regenerate
it from a solver-modified file. Exit 0 means PLAN_ONLY or BLUEPRINT_RULE_CHECKED;
read the JSON. Exit 1 invalid input, exit 2 incomplete proof chain. A missing
certificate is not proof; a rejected certificate does not refute the statement.
Even a valid proof for a later node is not executed if a declared prerequisite
lacks RULE_CHECKED. This strict policy checks the chosen plan, not whether
another proof could bypass an unnecessary dependency.

Example: from forall x (P(x) → Q(x)), forall x (Q(x) → R(x)), P(a),
derive L1 = Q(a), then L2 = R(a), then L3 = Q(a) ∧ R(a).
The first two use universal elimination and implication elimination; the
third uses conjunction introduction. The example is conditional on those
premises and does not assert them for a domain of actual objects.

The dependency logic is the transitivity of entailment: if Γ entails all
declared dependencies and Γ together with those dependencies entails C,
then Γ entails C. This conclusion relies on the correctness of the existing
restricted rule checker; it is not a machine-checked metatheorem about its code.
Inconsistent global premises may make entailment vacuous. Examine premise
truth and consistency separately.

The idea is independently implemented, inspired by project-separated statement
and proof inventories and blueprint review in the cited repositories:
https://github.com/vltanh/formalize-math-paper
https://github.com/VeryMath/AI4Math-Auto-Research
https://github.com/monotykamary/math-skill
No external code, proof or model requests are executed.
