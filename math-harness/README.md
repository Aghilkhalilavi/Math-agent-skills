# Math Research Harness — 1.1.0 (offline)
A bounded Python coordination layer over the existing typed solver, Math Logician,
real agent/skill/review loop with synthetic transport, and reviewed lesson gates. Inspired by Open Math Harness, Obsidian and MathLive; independent
implementation, not a port or copy of their software. It is not a microkernel,
an OS sandbox, an OCR engine, a Lean runner, or parallel LLM orchestration.

## Quick start (from math-harness/)
The existing math-agent dependencies are required (Python 3.10+, SymPy).
Inspect the typed JSON and record its digest independently; use the known digest
in future runs, not a freshly recomputed digest from an untrusted replacement.
Example (POSIX shell, trusted bundled fixture):
```sh
H=$(python harness.py hash examples/job.json)
python harness.py run examples/job.json --expected-sha256 "$H" --output run.json
python harness.py note examples/job.json --expected-sha256 "$H" --output vault/Run-001.md
D=$(python harness.py hash examples/transcription.json)
python harness.py intake examples/transcription.json --expected-sha256 "$D" --source examples/source.txt
python -m unittest discover -s tests -v
```
The sample is fictional and hand-written, not an actual OCR call. For a real
MathLive transcription, keep the source and verify the LaTeX against it.
Use the draft schema in examples/transcription.json. Acknowledgement
(`--acknowledge-review`) is an operator assertion, not authenticated identity
or proof. It is rejected while any uncertain tokens remain. Use a new output
path to preserve old records.

For reviewed learning, inspect an existing fixture (e.g.
../math-agent/examples/14-lesson-review.json) and use `lesson` with its frozen
digest. Without output it performs only fixture review; an output path plus
`--acknowledge-review` invokes the existing catalog-restricted approval gate.
The existing agent runtime, not this harness, consumes the approved record.

## Authority and failure policy
Operator-selected inputs and digest; one fixed typed operation or bounded
existing lesson review per invocation. No dynamic command or executable path
from JSON. No shell, network, automatic installation or model calls. Output
uses exclusive creation; a blocked or unresolved case is not a proof of
falsehood. Exit 2 = invalid/blocked, exit 3 = needs review or fixture revision.
This is application-level input validation, not process isolation or a signed
audit log. File paths and SHA-256 identity are under the trusted local
operator's control; this does not defend against a malicious local process.
Standalone notes are evidence views, not automatic trusted memory or rules.
No MathLive/Obsidian installation is bundled; use the supplied vault templates
with a separately installed Obsidian. See SOURCES.md for primary documents.

## Validated hierarchy (recommended workflow.py)
First preserve the operator's original question and the typed job or encoded
logic task. Independently inspect and pin the canonical manifest digest.
The manifest is data, never authority to call arbitrary tools, providers or files.
Use a separately pinned evidence file for a logic proof, finite countermodel or
synthetic model replay. Three mutually exclusive branches:
- typed: plan domain and council, run one allowlisted typed calculation and its
  existing independent certificate where available; no SKILL.md runtime loading.
- logic: one encoded proof, finite witness or propositional truth-table check by
  Math Logician; a rejected proof does not become valid because a truth table
  independently establishes entailment. No first-order proof search is initiated.
- agent_fixture: an actual bounded agent loop, selected skill text, locked tool
  request, typed output binding and strict same-model-style synthetic advisory
  review. The only provider is the hard-coded replay transport. A staged role
  is not a running model. All provider responses are authored fixtures.

Examples (from math-harness/, POSIX):
```sh
M=$(python harness.py hash examples/workflow-typed.json)
python workflow.py examples/workflow-typed.json --expected-sha256 "$M" --output typed-run.json
M=$(python harness.py hash examples/workflow-logic.json)
E=$(python harness.py hash ../math-logician/references/example-proof.json)
python workflow.py examples/workflow-logic.json --expected-sha256 "$M" --evidence ../math-logician/references/example-proof.json --evidence-sha256 "$E"
M=$(python harness.py hash examples/workflow-agent-fixture.json)
E=$(python harness.py hash examples/fixture-wire.json)
python workflow.py examples/workflow-agent-fixture.json --expected-sha256 "$M" --evidence examples/fixture-wire.json --evidence-sha256 "$E" --output vault/Hierarchy-001.md --markdown
```
The example digests are computed from trusted bundled fixtures for convenience.
For real use record the digest after inspecting the original input and compare
against that recorded value; recomputing after untrusted replacement defeats
the purpose. The output path must not exist. Optional reviewed reminders are
accepted only on the synthetic agent branch with both --lesson-store and
--lesson-sha256; the existing reviewed_memory gate reruns applicable fixtures.
Do not mistake these authored fixtures for independent mathematical evaluation.

Receipt events: INTAKE_LOCKED → COUNCIL_PLANNED → the selected actual execution
branch → RELEASE_GATE. The vault receives only evidence views on explicit
export. It never writes to the approved rule catalog or changes an input.
The project-aware-agent governs separate project editing, validation and
release; it is not called for every proof step. A blocked or uncertain route
cannot become a verified result through a later note or memory entry.
The logical checker, local certificate verifier, advisory reviewer and human
must not be conflated. The manifest hash is not an authenticated user identity.
See ../qa/hierarchy-audit.md for regressions and evidence.
