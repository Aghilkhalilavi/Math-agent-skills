#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
cd "$ROOT"
bash tests/run-skill-smoke-test.sh
python3 -m unittest discover -s tests -v
python3 scripts/package_skill.py --root "$ROOT" --output "$TMP/skill.zip"
python3 - "$TMP/skill.zip" "$TMP/extracted" <<'PYZIP'
import sys, zipfile, stat
with zipfile.ZipFile(sys.argv[1]) as z:
    assert z.testzip() is None
    names=set(z.namelist())
    assert {"SKILL.md","agents/openai.yaml","evals/evals.json","evals/trigger_queries.json"} <= names
    assert stat.S_IMODE(z.getinfo("scripts/build.sh").external_attr >> 16)==0o755
    assert not any(n.startswith(("legacy/","general-scripts/","handout/")) for n in names)
    z.extractall(sys.argv[2])
PYZIP
bash "$TMP/extracted/tests/run-skill-smoke-test.sh"
echo "PASS: current skill package round trip."
