#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

for required in \
  SKILL.md README.md CHANGELOG.md .chktexrc scripts/lint.sh scripts/audit_research_run.py assets/research-run-example.json tests/test_research_run.py \
  assets/persian-font-profile.tex references/persian-typography.md assets/AGENTS.md.template assets/job-ticket-template.md assets/prompt-library.md \
  assets/research-log-template.md assets/research-evidence-matrix.csv \
  references/architecture.md references/build-protocol.md references/research-protocol.md \
  references/reviewer-checklist.md references/research-source-catalog.md \
  references/research-basis.md references/open-source-patterns.md references/content-retrieval.md \
  scripts/build.sh scripts/pdf_qa.sh scripts/render_mindmap_fallback.py scripts/source_integrity.py \
  scripts/build_manifest.py scripts/validate_research_register.py scripts/retrieve_content.py \
  diagrams/master-mindmap.mmd diagrams/master-workflow.mmd \
  references/advanced-research-and-revision.md scripts/ranked_retrieval.py scripts/scholarly_metadata.py scripts/revision_preview.py \
  assets/l3build-example/build.lua assets/l3build-example/testfiles/identity.lvt assets/l3build-example/testfiles/identity.tlg tests/test_advanced.py \
  tests/README.md tests/test_regressions.py tests/test_retrieval.py tests/run-skill-smoke-test.sh; do
  test -f "$ROOT/$required" || { echo "FAIL: missing package file $required" >&2; exit 1; }
done

grep -Eq '^  version: "[0-9]+\.[0-9]+\.[0-9]+"$' "$ROOT/SKILL.md"
for required in references/math-visual-design.md assets/templates/math-education-template/main.tex assets/templates/math-education-template/mathbook.cls assets/templates/math-education-template/config/fonts.tex assets/templates/math-education-template/fonts/OFL.txt "assets/templates/math-education-template/fonts/XB Niloofar.ttf" "assets/templates/math-education-template/fonts/XB NiloofarBd.ttf" assets/templates/math-education-template/scripts/flatten.py assets/templates/persian-math-handout.tex assets/templates/persian-math-handout-preview.pdf schemas/exam-analysis.schema.json scripts/validate_exam_analysis.py scripts/execution_guard.py; do
  test -s "$ROOT/$required"
done
grep -q 'Mandatory exam-specialist protocol' "$ROOT/references/exam-specialist.md"
grep -q '20 mandatory sections' "$ROOT/SKILL.md"
grep -q 'three-stage agent' "$ROOT/SKILL.md"
grep -q 'execution_guard' "$ROOT/SKILL.md"
grep -q 'SEQUENTIAL_SELF_REVIEW' "$ROOT/SKILL.md"
grep -q 'FULL_TEXT_REVIEWED' "$ROOT/references/research-protocol.md"
grep -q 'METADATA_VERIFIED' "$ROOT/references/research-protocol.md"
python3 "$ROOT/scripts/validate_research_register.py" "$ROOT/assets/research-evidence-matrix.csv" | grep -q 'EMPTY TEMPLATE'
for script in "$ROOT"/scripts/*.sh "$ROOT"/tests/*.sh; do bash -n "$script"; done
python3 - "$ROOT" <<'PYCODE'
from pathlib import Path
import sys
for path in (Path(sys.argv[1]) / "scripts").glob("*.py"):
    compile(path.read_bytes(), str(path), "exec")
PYCODE
echo "PASS: standalone Skill package structure, metadata, research protocol, templates, and scripts validate."
