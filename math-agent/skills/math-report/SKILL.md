---
name: math-report
description: Report math proofs, evidence, uncertainty and artifacts.
---
# Report
- State original question, domain and assumptions.
- Give final result and a step-by-step derivation; show rejected candidates.
- Separate analytic proof, numerical test, formal verification and source match.
- Identify enabled tools actually used, versions and limitations.
- Label VERIFIED, REFUTED, UNRESOLVED or UNSUPPORTED truthfully. The local
  adapter's VERIFIED means an exact supported route ran, not a universal proof
  checker for arbitrary mathematics.
- When files are requested, generate from one canonical TeX source, compile
  without shell escape and inspect every page. Use numbered references.
