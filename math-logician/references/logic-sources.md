# Mathematical basis and limitations

These sources inform the original local implementation; no upstream code or
proof kernel is bundled. Rule identifiers, arities and side conditions are
fixed by the executable `RULES` table and `format.md`, not by model suggestions.

| Source and locator | Rule/design transfer |
|---|---|
| *forall x: Calgary*, Ch. 36, Appendix C, [natural deduction](https://forallx.openlogicproject.org/html/Ch36.html) | Classical natural deduction; lexical assumption discharge, quantifier freshness, capture-free replacement. |
| Open Logic Project, *Intermediate Logic*, Ch. 7, [Semantics of First-Order Logic](https://builds.openlogicproject.org/courses/intermediate-logic/il-print.pdf) | Nonempty structures, total interpretation, assignment and recursive satisfaction. A countermodel satisfies premises and falsifies goal. Finite-search exhaustion is not general entailment. |
| Andreotti, Lachnitt & Barbosa, *Carcara: An Efficient Proof Checker and Elaborator for SMT Proofs in the Alethe Format*, TACAS 2023, §3 [paper](https://doi.org/10.1007/978-3-031-30823-9_19) | Separate problem and proof; report invalid or unfinished steps separately from complete checking. This checker has no Alethe input and implements no Carcara code. |
| Lean 4 Language Reference, [Axioms](https://lean-lang.org/doc/reference/latest/Axioms/) and [Validating a Lean Proof](https://lean-lang.org/doc/reference/latest/find/?domain=Verso.Genre.Manual.section&name=validating-proofs) | Check exact statement and axiomatic dependencies; admitted proof obligations are not proof. Lean is not integrated into this checker. |

Do not equate classical first-order completeness with decidability. The
local proof tree checker is a tested, conservative subset implementation,
not a verified kernel, complete proof search engine, mathlib, or automated
natural-language formalizer. A certificate can establish derivability only
relative to the exact encoded premises, whose truth/applicability and
correspondence with the original mathematical problem remain separate.
Never import a theorem from another foundation or a heuristic as a primitive
rule. Promote new rules only after explicit scope, side conditions, source,
positive and adversarial tests and review. For domain-specific mathematics use
an independent theorem-hypothesis check or authorized formal system.
