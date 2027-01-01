---
name: math-parse
description: Preserve math notation, assumptions, domains and goals.
---
# Parse
- Preserve the exact statement, variables, constraints and requested output.
- If the statement comes from a picture, distinguish visible symbols from
  uncertain transcription. Request missing text; never invent it.
- Identify equation, range, parameter branch, counting, or universal proof.
- Extract quantifier order, ambient definitions, explicit/implicit hypotheses,
  well-definedness and necessary versus sufficient conditions. If ambiguity
  changes the result, ask or distinguish cases before solving.
- Use a typed JSON schema from the project README only if the input matches
  exactly. Never replace a general problem with a narrower one silently.
- Record original statement and any mathematically equivalent transformations.
- Hand the result to math-solve. If ambiguous, stop and ask.
