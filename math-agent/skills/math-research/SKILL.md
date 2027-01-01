---
name: math-research
description: Route math research, verification and evidence reporting.
---
# Agent orchestration

This skill is a reusable operating procedure, not an independent agent.

1. Preserve the original user statement and explicit goal; ask for missing assumptions.
2. Load math-parse if transcription or classification is needed.
3. Load math-solve, then solve independently of published answer keys.
4. Load math-verify before acceptance. On failure, reconsider assumptions and
   retry within an explicit budget. Stop if proof or computation remains unresolved.
5. For source research, load math-source after recording the independent solution.
6. Load math-report to deliver the answer, proof/check, sources, uncertainty and
   available artifacts. Distinguish tool execution, inference and external findings.

For open problems identify the exact claim, known results and scope of checked
sources; track failed routes, subclaims, and unresolved obligations. Do not infer
novelty from missing results or promote an experience without fresh validation
and explicit approval.

If the current authorized project directory contains the supplied local adapter,
read its README, select a supported JSON schema, and run it using a permitted
terminal. Do not assume it is installed, do not install dependencies without
approval, and do not claim that a human or model's full proof was validated
by the adapter. Use an actual formal checker only if available and applicable.
