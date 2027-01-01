# Formal task contract

This is a small, original certificate checker for **classical first-order logic
with equality and nonempty domains**; variables may be free, and entailment is
under every interpretation and assignment satisfying the declared premises.
It is not a full theorem prover, verified kernel, mathematical knowledge base,
Lean parser, solver API, or natural-language autoformalizer. There are no
built-in domain axioms (e.g. group theory or calculus). The caller must prepare
and inspect the formal task independently. A hash binds bytes at the normalized
syntax level, not semantic correspondence or identity.

## Syntax (JSON arrays)

- Terms: `["var","x"]`, `["const","a"]`, `["fn","f",term1,...]`.
- Formula: `["false"]`; `["pred","P",term1,...]` (zero arguments denotes a
  propositional atom); `["eq",term1,term2]`; `["and",A,B]`,
  `["or",A,B]`, `["imp",A,B]`; `["forall","x",A]`,
  `["exists","x",A]`. Negation is `["imp",A,["false"]]`. A biconditional
  can be encoded as a conjunction of two implications.
- Names: ASCII letter then up to 31 ASCII letters/digits/underscores. Each
  nonvariable symbol has one kind and arity; predicates have 0–8 arguments
  and functions 1–8.
- Task JSON has exactly `premises` (array of formulas) and `goal` (formula).
  Obtain the SHA-256 from the local checker with `--task task.json`, with no
  certificate. Compare original and encoded statement; freeze the task.
- The certificate, authored by the solver, has only `task_sha256` and `proof`.
  Each proof node has `rule`, `formula`, `children` plus only the auxiliary
  fields in the table below. Children form a proof tree. The root must exactly
  match the trusted task goal. Premises are not inferred from the proof.
  Formula equality is syntactic; alpha-equivalent but differently spelled
  formulas may be conservatively rejected. No implicit rewriting.
- 65,536 bytes/file; 32 premises; 32 nested formula/proof levels, 512 formula
  nodes, 256 proof nodes, at most 12 propositional atoms for exhaustive truth
  tables. Unsupported/oversized cases are rejected or marked undecided.

## Rule reference

Let Γ be the trusted premises and Δ the currently open local assumptions.
Subtrees for introduced assumptions have lexical scope; premises and local
assumptions are checked separately.

| JSON rule | Children in order | Required conclusion / conditions | Extra |
|---|---|---|---|
| premise | none | A in Γ | none |
| assumption | none | A in Δ | none |
| and_i | A, B | A∧B | none |
| and_l / and_r | A∧B | A / B | none |
| or_l / or_r | A / B | A∨B | none |
| or_e | A∨B, C under A, C under B | C | none |
| imp_i | B under A | A→B; discharge A | none |
| imp_e | A→B, A | B | none |
| false_e | ⊥ | A | none |
| raa | ⊥ under A→⊥ | A (classical reductio) | none |
| forall_i | B | ∀x B; x not free in any premise/open assumption | none |
| forall_e | ∀x B | B[t/x], capture-free | term: t |
| exists_i | B[t/x] | ∃x B, capture-free | term: t |
| exists_e | ∃x B, C under B[e/x] | C; e not free in Γ, Δ, ∃x B or C | eigen: e |
| eq_refl | none | t=t | none |
| eq_e | s=t, B[s/x] | B[t/x], both substitutions capture-free | variable: x; template: B |

Substitution replaces **free** occurrences only; when a variable would be
captured, the checker refuses the proof rather than silently changing binders.
A user can construct a new, consistently spelled certificate. Universal
introduction requires freshness even in unused declared premises; this is a
conservative restriction. An invalid or unsupported derivation does not refute
its goal.

## Command and verdicts

```bash
python scripts/judge.py --task references/example.json --certificate references/example-proof.json
python scripts/test_judge.py
```

JSON fields report:
- `proof_status=RULE_CHECKED`: rule-by-rule certificate under exactly the
  declared premises. This custom checker has been tested but not formally
  proved sound as a software implementation.
- `PROOF_REJECTED`: first offending tree locator (root.1, root.2, etc.) or
  task hash mismatch. No verdict of falsity follows solely from rejection.
- `NO_CERTIFICATE`: no submitted derivation.
- `semantic.status=VALID_BY_TRUTH_TABLE` or `COUNTERMODEL`: exhaustive
  propositional check or concrete assignment for which premises true and goal
  false. A valid sequent with inconsistent premises is flagged as vacuous.
  `NOT_DECIDED`: first-order task or atom limit; not a claim of falsehood.
- `INVALID_INPUT`: malformed data, duplicate keys, I/O or limits.
- Exit 0: accepted rule certificate or complete propositional entailment
  with no submitted invalid proof. Exit 1: malformed input; 2: countermodel
  or undecided; 3: rejected certificate. Consume JSON rather than treating a
  process exit or absence of complaint as proof of the original statement.

## Finite countermodels (optional)

```bash
python scripts/judge.py --task references/quantifier-task.json --countermodel references/quantifier-model.json
python scripts/judge.py --task references/quantifier-task.json --search-domain 2
```

A witness is exactly `task_sha256`, `domain_size`, `interpretation`,
`assignment`. Domain elements are integers 0 through domain_size−1
(nonempty, maximum 8). Provide every and only nonvariable symbol of the
task: constants are element indices; function tables are lists of element
indices; predicate tables are lists of JSON Booleans. Tables have exactly
n^arity entries indexed by lexicographic argument tuples, rightmost
argument fastest. A zero-ary predicate uses one Boolean. The assignment
must give exactly the free variables of premises and goal. Bound variables
are lexically scoped. Equality is identity, not an arbitrary predicate;
distinct constant symbols may denote the same element. Limits: 4,096
interpretation table cells, 200,000 evaluation steps. Search is explicit,
up to size 3, at most 4,096 complete structures/assignments and 64 search
cells; it checks finite structures only.

`finite_model.status=COUNTERMODEL` reports the explicit witness, all premise
truth values and false goal. `NOT_A_COUNTERMODEL` means this witness does
not refute the sequent; `MODEL_REJECTED` means malformed/wrong task;
`NOT_DECIDED` means bounded evaluation or search did not settle it.
No countermodel found is never validity. An accepted proof and a semantic
countermodel are incompatible; report checker inconsistency, not proof.
A supplied model is evaluated independently of certificate validity.
Exit 2 includes countermodels, non-refuting witnesses and unresolved search;
a malformed model returns 1 (unless a proof failure takes precedence).
Read JSON, not only exit code. For a supplied non-refuting witness exit 2
even if a separate certificate is valid.

Example: `∀x ∃y R(x,y) ⊢ ∃y ∀x R(x,y)` is invalid: domain {0,1},
R is identity. A witness has both diagonal entries true, both others false.
Every x has a y but there is no shared y.

## Integration and limits

Keep the trusted task in the caller's control; hand the solver only the task
and syntax contract. Pass the independently accepted task and the returned
certificate to this checker as separate data. Use --expected-task-sha256 DIGEST
with the digest independently recorded before solving. A digest calculated
from the solver’s modified task is not an independent lock. The existing Math Agent's
self-critique and typed arithmetic certificates are separate evidence channels.
This component does not replace them; the companion exposes an explicit offline operator-controlled entry point, not a provider tool.
For a real natural-language problem, review representation, theorem premises,
proof and source provenance separately. For Lean, independently validate the
exact statement, checked imported target, axioms and admitted obligations in a
trusted, isolated environment; do not execute arbitrary solver-produced Lean
or claim Lean certification from this Python checker.

No credentials, network requests, arbitrary eval or paid model calls. Logical
rules are standard; code, test cases and schema are original. Tests include
both supported and intentionally invalid proofs; they are development
regressions, not a held-out model or formal soundness evaluation.

## References

1. Stanford Encyclopedia of Philosophy, *Classical Logic*, sections 2–4:
   https://plato.stanford.edu/entries/logic-classical/
2. *forall x: Calgary*, natural deduction for first-order logic, Ch. 36 and
   Appendix C: https://forallx.openlogicproject.org/html/Ch36.html and
   https://forallx.openlogicproject.org/html/A3.html
3. Lean Language Reference, *Validating a Lean Proof*:
   https://lean-lang.org/doc/reference/latest/find/?domain=Verso.Genre.Manual.section&name=validating-proofs
   (methodology only; Lean not executed here).
