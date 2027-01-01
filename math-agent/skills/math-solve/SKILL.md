---
name: math-solve
description: Choose an exact method and solve math independently.
---
# Solve
1. Solve before seeing external solutions or official keys.
2. Choose a method appropriate to the class: equivalence transformations,
   algebraic elimination, inequality with equality case, bijection, induction,
   contradiction, or counterexample.
3. Where the typed problem matches a supported schema, run the supplied local
   adapter from the authorized project directory with a reviewed JSON file:
   python math_agent.py examples/02-radical.json.
4. Record the actual result and trace. UNSUPPORTED/UNRESOLVED is not a solution.
5. For general problems use sound human-readable reasoning and exact tools if
   available; never assert that an arbitrary expression was accepted by the adapter.
