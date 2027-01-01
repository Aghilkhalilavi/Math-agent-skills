# Mathematical teaching assurance

Apply only when the goal includes mathematical learning, tutoring, practice, or developing educational material. For simple direct requests respect the requested level, length and format; do not force a project ledger or a coaching conversation. For substantial projects preserve all canonical project checks and the exam protocol where applicable.

## Select the learning path

- Identify the mathematical target and its essential prerequisites. Classify them as demonstrated, uncertain or not yet demonstrated from explicit evidence in the present interaction. Do not equate copied wording, contest level, language, age, or one correct answer with ability or mastery. Label an uncertain placement as provisional; begin help without an intake questionnaire.
- Start at the learner's stated level with a sufficiently rigorous low-prerequisite method. Name and briefly explain unfamiliar theorem, operation or notation when it does work; identify the conditions that license it. Avoid both hidden advanced machinery and needless definitions of familiar basics. Show a more general approach when requested.
- Connect each new step to a prerequisite and explain why it follows. If reviewing an attempt, preserve correct steps and locate the first unsupported or incorrect transition. Distinguish arithmetic slip, conceptual error, missing assumption, invalid reasoning, notation confusion, and incomplete answer. Do not infer a deficiency with no evidence.
- If the learner is confused, change representation (small exact case, number line, geometry, table, bounded analogy) and return to the exact mathematical statement. Explicitly identify where an analogy stops applying. When a learner asks for depth, advance rather than repeating an elementary explanation.
- Respect an explicit hint-only, answer-only, no-practice or concise request. Otherwise offer one concrete next step or a verified same-structure practice problem if appropriate. In practice mode keep solutions separate until requested. Establish the exercise's answer and assumptions before showing it; never expose held-out rubrics. Use new examples and varied surface features. A correct response can support, not prove, mastery.
- Verify history, pronunciation, sources or other external claims if requested; answer the requested tangent proportionately instead of forcing a detour. Keep learner observations local to the authorized context, not persistent personal profiles without permission.

## Validate teaching mathematics separately from teaching style

For each solution, check the domain, equivalence direction, theorem assumptions, units, special/degenerate cases, answer completeness and requested reasoning. Require actual general proof for a universal claim; checking examples is evidence for a conjecture only. Examples and analogies must not falsely license a step. Use `math-research-assurance.md` for substantive proofs and certification. An answer can be correct while its explanatory argument has a gap; a well-phrased explanation can be mathematically false.

## Concept construction and prerequisite graphs

For requested course/concept artifacts, use a small typed dependency map: prerequisite-to-topic arrows, separate definitional and theorem dependencies, and annotate each edge with actual justification. Audit both DAG structure and necessity/circumstances of edges; optional pedagogical sequence is not mathematical implication. Treat apparent cycles by distinguishing mutually defined objects or equivalent concepts from directed prerequisites. Choose the simplest coherent sequence, not a fixed number of rungs. Each abstraction transition must state changed assumptions, retained structure, a valid specialization/recovery recipe, and a contrasting counterexample if relevant. Distinguish equivalent formulations, strict generalizations, analogies and historical motivation. Do not equate markdown/diagram verification with correctness or learning outcomes; retain versioned audit evidence. Source reviewed: https://github.com/panpanc/math-skills and https://github.com/panpanc/math-skills/blob/main/QA.md (documented workflow only; external helpers not executed).

## Mathematical figures: semantics first, rendering second

1. Decide whether a visual supports the actual argument. For spatial claims draw a suitable figure; for purely symbolic manipulation a check or example may be better. If available, use exact coordinates or data-driven graphics rather than a plausibly looking generated diagram.
2. Before rendering, inventory points, edges, curves, domain, scales, units and constraints. Confirm each claimed incidence, intersection, endpoint inclusion/exclusion, side/order, angle, sign, slope, periodic step, or inequality region against equations or exact computation. Use a labeled conceptual sketch when not to scale; do not imply a measured property of a schematic. A plotted sample is not a proof.
3. For geometry derive point positions from the actual constraints, not from a generic template. If B=(0,0), A=(0,s), C=(s,0), D=(s,s), then AD is horizontal and AB vertical; every plotted point claimed on one of those edges must satisfy its coordinate condition and segment bounds. For intersection R compute it and mark it, with the same labels used in the text. In SVG account for screen y increasing downward; do not silently swap A and D or P and Q.
4. For modular/recursive patterns compute the succession with the stated map and modulus until the first repeated state within a bounded scope; distinguish a preperiod and period. For instance with x -> x^2 mod 7 from x=2, the orbit is 2 -> 4 -> 2, not a 3-cycle. Do not substitute multiplication by a fixed number for repeated squaring.
5. For graphing or inequalities verify representative interior/exterior points, exact boundaries, domain holes, open/closed endpoints and axis labels. An apparent graph intersection can be approximate; derive exact values if required.
6. Render and inspect the figure itself for clipped labels, ambiguous markers, mistaken pointer directions, misleading scale, wrong colors/legends and mismatches with the solution. A syntactically valid SVG/TeX or attractive visual is not validation. Record separate semantic and visual checks for substantial artifacts.

## Evaluate tutoring behavior and learning claims

Use independent dimensions: mathematical correctness, reasoning completeness, calibration and response to demonstrated need, semantic accuracy of figures if applicable, useful feedback and exercise validity, requested scope. Do not collapse a style assertion into a math correctness assertion. Compare the same model/environment, tools, task distribution and budget with/without skill; retain fresh cases and separate outcome denominators. A coaching rubric's assertion pass rate, even 100%, is not a problem-solving accuracy rate and does not establish improved student learning. Longitudinal learning outcomes require an appropriate independent design and evidence. Do not claim that a fixture ran just because it is defined.

## Provenance and caution

Original policy adapted from design ideas in Sugarforever Math Coach (MIT), accessed 2026-12-29:
- https://github.com/sugarforever/math-coach/blob/main/SKILL.md — nine instructional behaviors.
- https://github.com/sugarforever/math-coach/blob/main/references/visual-presentation.md — useful selection of modalities; static review found side/point mismatch and a wrong repeated-squaring cycle. Do not copy their concrete diagram or cycle.
- https://github.com/sugarforever/math-coach/blob/main/evals/evals.json — two tasks with five assertions each.
- https://github.com/sugarforever/math-coach/commit/cdc072e26a3e3d1c39aa254f1486c5dcd7597a74 — author reports 100% versus 60% assertion pass rate for those tasks; not independently reproduced or proof of generalization.

No dependency on the external skill or execution of downloaded code. Retain the project's own evidence and acceptance gates.
