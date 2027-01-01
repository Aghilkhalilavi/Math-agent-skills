# Quality gates, regression, protection and delivery

Before implementation classify required/optional gates (all initially required; requirements, integrity and delivery cannot be excluded), expected evidence and test scope. Mark genuinely irrelevant optional gates NOT_APPLICABLE with reason. Canonical statuses: PASS, FAIL, PARTIAL, NOT_RUN, NOT_AVAILABLE, NOT_APPLICABLE. Any recorded FAIL on the current candidate, including an unlinked check, blocks acceptance; unresolved important claims block even with an optional domain gate; missing required PASS blocks acceptance, optional incomplete is conditional. Never downgrade required gate or hide failure to ship. Reviewer issues ACCEPTED, ACCEPTED_WITH_WARNINGS, or REJECTED. Record reviewer type and real observation. Do not describe Sequential Self-Review as independent.

| Gate | Actual evidence expected |
|---|---|
| requirements | requirement-to-content/test matrix, measured coverage, missing tasks |
| domain | specialist check and unresolved important claims, exact evidence |
| logic | assumptions, calculation/argument, boundary/counterexample as relevant |
| sources | access status, precise citations, current evidence/conflicts |
| integrity | separate baseline/candidate, actual diff, protected assets and scope |
| build | declared environment/deps, actual command and exit/log, requested output |
| visual | actual render and inspected count/locations; accurate labels/data/RTL |
| consistency | single shared metadata, explicit typed comparisons or extracted values |
| security | permission, trusted dependencies, sensitive data and output review |
| reproducibility | fresh extraction/checkout, documented environment and rebuild/retest |
| regression | old and new relevant checks, failure fixtures, observed outputs |
| delivery | existing nonempty correct artifacts, sources, package manifest and access |

Regression: compare prior expected outcomes to new; create a minimal failing fixture before a bug fix when feasible; record cause, absent guard/test, similar paths, actual change, retest and prevention. No untested fix claim. Avoid whole-project reruns only where dependency and risk analysis supports targeted tests. Review candidate after last mutation. Keep observations bound to candidate hashes and record method/environment. Reproducibility requires actual fresh rebuild; non-deterministic artifacts may be compared by declared semantic, visual or performance criteria. An archive CRC/hash pass alone is not a rebuild. Visual review samples are samples; report counts and scope, and check full pages where risk demands. For shared titles/versions/counts/tables/graphs compare structured data and actual extracted metadata/text/render; JSON comparator covers only declared JSON pointer comparisons.

Delivery: include requested final artifact plus editable source, essential data, build/test commands, state snapshot, changelog, QA and remaining blockers. Use explicit allowlist, exclude secrets, caches, duplicates, temporary outputs and fonts; retain required external dependency manifest. Verify archive in fresh directory and rerun required tests before release. If missing or rejected, deliver labelled partial candidate/diagnostics and retain last accepted baseline. A file path is not a user-visible link until verified by host. A finalized local ledger is not proof of actual user receipt. No automatic external actions.

For 2.1 guarded projects `execution_guard.py` adds required output format/health and state checks (14 gate categories overall), typed identity and optional archive-to-source comparisons, explicit warning handling and measured audit units. A local READY_FOR_HANDOFF receipt is not a user-visible link. See `execution-contract.md`.

## Blocked delivery in practice

If a build is blocked, retain the previous accepted PDF; never rename or archive it as the new integrated output. In a separate fresh staging root, package only authorized current sources/dependencies, manifest and explicit build instructions; verify extraction and test what is runnable. Label the package `source_unbuilt` (or equivalent), record the exact failed tool/dependency, required pending outputs and quality gates in the portable ledger/evidence, and state that a successful extraction is not reproducibility of the missing output. An optional standalone supplement is a distinct deliverable only if actually produced and reviewed; never substitute it silently for the full book. Preserve logs, version, and relevant source inputs for the next authorized environment. Never auto-install dependencies or claim a different renderer has produced the requested original-format artifact.
