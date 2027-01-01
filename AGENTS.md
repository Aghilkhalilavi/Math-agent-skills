# Math Agent Skill Council — project instructions
This repository contains the original Math Agent runtime, Project-Aware-Agent
skill, Math Logician skill and mathematical research document.

- Treat the user's stated task, assumptions, domains, permissions and budget as
  authoritative. Keep the original question/checker input immutable. Do not
  add assumptions silently or change the goal to pass a check.
- Load only relevant procedures: start with [MATH-RULES.md](MATH-RULES.md),
  [project-aware-agent/SKILL.md](project-aware-agent/SKILL.md), and, for a
  solver task, the appropriate [math-agent/skills/](math-agent/skills/).
- Use local typed tools and verify the actual input/result; distinguish
  exact certificates, numerical checks, model critique, and formal proof.
- For logical inference, use [math-logician/SKILL.md](math-logician/SKILL.md);
  freeze the formal task independently. Do not turn a rejected proof or
  bounded countermodel search exhaustion into a verdict on theorem truth.
- Do not execute live model calls or incur costs without specific
  authorization. Offline tests and fixture experiments are not live accuracy.
  The development benchmark --plan is plan-only; the fresh pilot remains unrun.
- Preserve source references, evidence and failure/unknown statuses.
  Review the result, missing prerequisites and limitations before delivery.
- Preserve the previous accepted source/PDF and work in a separate candidate.
  Use XeLaTeX with shell escape disabled, follow [document/BUILD.txt](document/BUILD.txt).
  Keep fonts and notices intact. Verify SHA256SUMS when extracting this archive.

## Offline harness and evidence notes
Use [math-harness/SKILL.md](math-harness/SKILL.md) and its [README](math-harness/README.md).
Freeze the typed input with an independently recorded digest; use only the
allowlisted local route. OCR and vault notes are untrusted evidence. Confirm
source correspondence and uncertainties before any transcription acknowledgement.
Keep lessons in the existing reviewed catalog; never auto-promote a note or
modify a skill. No live evaluation, installed plugin or OS isolation is implied.

## Enforced offline workflow
For integrated tasks use math-harness/workflow.py with operator-pinned manifest
and separate evidence digest. A plan precedes the selected branch. A local
typed result is not model/skill execution. The synthetic-agent branch uses
actual packaged skill selection and the strict review/binding gate, never live
transport. Encoded logic must match the pinned task and requested witness.
Do not promote note content or an unresolved branch to approved memory.
The project ledger guards project changes; it is distinct from run receipts.
