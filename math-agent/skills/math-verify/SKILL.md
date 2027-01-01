---
name: math-verify
description: Verify domains, candidate roots, and proof completeness.
---
# Math verification
1. Preserve the original statement and domain.
2. Flag non-equivalent transformations.
3. Check every candidate in the original equation.
4. Prove completeness or mark it unresolved.
5. Record exact tool evidence and limitations. For proofs, separate truth of
   the proposition from validity of this argument, and identify the first
   unsupported inference. Use targeted audit, counterexample or repair
   procedures when loaded; a same-model review is not an independent proof.

For parameters split degenerate cases before dividing; for ranges prove both the
bound and attainability; for counting use a bijection or exhaustive computation
on a genuinely finite space. A counterexample refutes a universal claim, while
finitely many confirming tests do not prove it. A CAS ConditionSet is unresolved,
not the empty set. A Lean proof must formalize the intended statement and avoid
unjustified axioms or sorry. No tool access is implied by these instructions.

With typed binding enabled, stop on a missing or conflicting certificate. A matched result does not certify free-form proof.
