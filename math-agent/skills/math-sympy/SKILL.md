---
name: math-sympy
description: Solve or check exact symbolic algebra, calculus, and linear algebra in Noto using typed jobs, explicit assumptions, and independent certificates where available.
metadata:
  source: "https://github.com/K-Dense-AI/scientific-agent-skills/tree/main/skills/sympy"
---

# Exact symbolic work in Noto

1. State the domain and assumptions. Use exact integers and rationals, and declare
   symbol assumptions explicitly when working in a trusted SymPy session.
2. For a supported problem, select the matching typed JSON job in
   [the Math Agent reference](../../README.md). Keep input data structured and
   reject fields outside the route. Keep free-form formula text out of the runtime
   parser.
3. Run the typed solver. For a linear system, substitute the result in the
   original equations. For a polynomial antiderivative, differentiate it back to
   the original polynomial and report the free constant. For equations with
   domain restrictions, check each candidate in the original equation.
4. Read the independent certificate status. Report `CERTIFICATE_VALID` only
   when the independent checker returns it for the exact job. Keep incomplete,
   conditional, and unsupported results explicit.

Load this procedure for an exact symbolic task. Noto already pins SymPy 1.14.0.
