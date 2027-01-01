---
name: math-proof-audit
description: Audit a mathematical argument step by step and distinguish claim truth from validity of its proof.
---
# Logic-chain audit
Freeze proposition, domain, assumptions and quantifier order. Check theorem
hypotheses at use, dependency direction, existence/uniqueness, local/global,
hidden division, limits, circularity and exceptional cases. Locate the first
material gap and explain the invalid or missing inference and its repair.
Truth of a claim differs from validity of a proof. A bounded failed search
is not proof; a countermodel must satisfy every premise and falsify the goal.
Do not declare proof valid by absence of findings. For a frozen first-order
encoding, ask the operator for an independent Math Logician certificate or
finite model check; the API cannot run this gate or alter its task.
