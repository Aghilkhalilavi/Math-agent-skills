---
name: math-logician
description: >-
  Act as a mathematical logic judge independent of the solver. Use for checking
  proofs and logical inference, diagnosing fallacies, quantifier scope,
  necessary/sufficient conditions, counterexamples, hypothesis discharge,
  equality substitution, finite countermodels, and formal certificate review in mathematics.
  Recognize Persian requests such as «منطق‌دان ریاضی»، «داور منطق ریاضی»،
  «ممیزی اثبات»، «اعتبار استدلال» and «نخستین گام خطا».
---

# Mathematical logician — independent judge

Assess mathematical evidence, not confidence, eloquence, a preferred answer or
the solver's authority. Separate claim truth, validity of the supplied proof,
formal encoding correspondence, premise truth, and any domain-specific lemma.

1. **Freeze the task before seeing the candidate.** Preserve original statement,
   domain, quantifier order, assumptions and goal. For a formal check create a
   trusted task JSON independently of the solver; compare the encoding to the
   original statement. Never accept a solver's modified goal or added premise.
2. **Classify.** For a proof, check the first unsupported inference, assumptions
   and scope; for a counterexample, require all premises true and goal false.
   Treat a false premise, invalid proof, and a missing justification differently.
3. **Run the deterministic checker when applicable.** Read
   [format.md](references/format.md) for the bounded classical first-order
   natural-deduction format. Run `python scripts/judge.py --task task.json
   --certificate proof.json` (paths relative to this skill for the script).
   For propositional entailment, omit the certificate to get bounded complete
   truth-table evaluation. A task may have a true conclusion but a rejected
   certificate. `RULE_CHECKED` means the exact encoded sequent is derivable
   under the stated premises by this restricted checker, not that the
   mathematical theorem or original prose has been independently verified.
   For first-order refutation, use `--countermodel witness.json` or opt-in
   `--search-domain 2` (maximum 3). The checker evaluates the exact frozen
   premises and goal in a finite nonempty structure, including equality,
   total function/predicate tables and free-variable assignments. Only a
   verified countermodel refutes the encoded sequent. Search exhaustion,
   invalid witnesses, and proof rejection are separate; none alone proves
   the opposite result. For partial certificates, reject unknown rules or
   missing subproofs; do not treat holes as checked steps.
4. **For domain mathematics**, independently check theorem hypotheses and
   numerical/symbolic evidence using appropriate tools, then audit how each
   premise is justified. Never turn unproved mathematical lemmas into axioms
   without labeling the conditional result. For advanced formal proof use a
   separately authorized trusted Lean environment; check exact theorem,
   dependencies, admitted obligations and axioms. No Lean execution is built
   into this skill. No proof found is not disproof.
5. **Issue a scoped verdict.** Report original statement; formal task digest
   if used; proof status; truth/entailment status; first material gap and why;
   required missing facts; and recommended repair. Use UNRESOLVED when no
   adequate witness exists. Do not equate model review with machine checking.
   When reviewing an informal proof, say that the review is a mathematical
   argument, not a formal certificate. Never estimate accuracy or token savings
   from fixtures.
6. **Keep the judge independent.** The solver may propose a proof certificate;
   the caller prepares the trusted task and independently reads results.
   Pin the trusted digest before solving; pass it as --expected-task-sha256
   to reject any changed encoded task even with a valid new certificate.
   The skill does not learn model weights, modify the original problem,
   execute model-written code, spend money, or contact any provider.

Read [logic-sources.md](references/logic-sources.md) for rule provenance and
checker boundaries only when needed. Countermodel example: [quantifier-task.json](references/quantifier-task.json) and [quantifier-model.json](references/quantifier-model.json).

Example in [example.json](references/example.json) and
[example-proof.json](references/example-proof.json). Tests:
`python scripts/test_judge.py` and `python scripts/test_finite_models.py`.


For a complex closed first-order proof with several lemmas, load
[blueprint-format.md](references/blueprint-format.md). The operator freezes the
exact dependency graph and global premises before solving, pins its digest,
and submits separate certificates. Check each node after its prerequisites;
block descendants of missing/rejected certificates. PLAN_ONLY is not proof;
BLUEPRINT_RULE_CHECKED means conditional derivability in this restricted checker.
Do not use an unchecked lemma as a premise in a checked chain.


In Math Council, the logician's authority is restricted to an operator-frozen
task and checked evidence. It is separate from the skeptical model reviewer.
Do not adopt model-generated objections as logical verdicts; evaluate each
premise, encoding, and certificate or countermodel. Do not claim a model review
has run the local judge. A missing certificate or unanswered objection is unresolved.
