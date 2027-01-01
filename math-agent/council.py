"""Seven-role math council: deterministic local planning, not seven agents."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from skill_router import DOMAINS, select

ROOT = Path(__file__).resolve().parent
ROLE_IDS = ("prompt_engineer", "agent_architect", "skill_architect",
            "research_mathematician", "mathematical_logician",
            "formal_verifier", "skeptical_reviewer")


def skeptical_text():
    path = ROOT / "skills" / "math-skeptical-review" / "SKILL.md"
    raw = path.read_text(encoding="utf-8")
    parts = raw.split("---", 2)
    if len(parts) != 3 or parts[0].strip() or not 1 <= len(parts[2].strip()) <= 2000:
        raise ValueError("invalid skeptical reviewer skill")
    return parts[2].strip()


def plan(question, selection=None, *, force_review=False):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 12000:
        raise ValueError("invalid question")
    if type(force_review) is not bool:
        raise ValueError("force_review must be boolean")
    selection = select(question) if selection is None else selection
    strict = force_review or not selection.compact
    proof_intent = "proof-audit" in selection.supplements or "proof" in selection.domains
    # No claim that the local checker can automatically encode arbitrary text.
    formal = "OPERATOR_OPTION" if proof_intent else "NOT_SELECTED"
    roles = [
        {"id": ROLE_IDS[0], "mode": "LOCAL_POLICY", "scope": "Preserve exact question and requested output; no prompt rewrite."},
        {"id": ROLE_IDS[1], "mode": "LOCAL_POLICY", "scope": "One shared call/tool/time/token budget; no automatic fallback."},
        {"id": ROLE_IDS[2], "mode": "LOCAL_POLICY", "scope": "Select existing domain, leaf and proof procedures only."},
        {"id": ROLE_IDS[3], "mode": "PLANNED_RUNTIME", "scope": "Solve or repair using the configured model and allowlisted tools only during solve."},
        {"id": ROLE_IDS[4], "mode": formal, "scope": "Operator-frozen first-order task or blueprint; not implicitly executed."},
        {"id": ROLE_IDS[5], "mode": "OPERATOR_OPTION" if proof_intent else "SCOPED_TOOL_ONLY",
         "scope": "Typed computation certificates or explicitly invoked local checker; no general Lean execution."},
        {"id": ROLE_IDS[6], "mode": "REQUIRED_ADVISORY" if strict else "SKIPPED_COMPACT",
         "scope": "Audit/re-audit, no tools; stop unresolved material or uncertain review. No formal verdict."}
    ]
    return {"status": "PLAN_ONLY", "question_sha256": hashlib.sha256(
        json.dumps(question,ensure_ascii=False,separators=(",",":")).encode()).hexdigest(),
        "domains": list(selection.domains), "procedures": list(selection.roles),
        "supplements": list(selection.supplements), "compact": selection.compact,
        "strict_review": strict, "roles": roles,
        "scope": "Deterministic plan, not seven executed models; no actual person participates."}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("question")
    p.add_argument("--domain", choices=["auto", "general", *DOMAINS], default="auto")
    p.add_argument("--force-review", action="store_true")
    a = p.parse_args(argv)
    print(json.dumps(plan(a.question, select(a.question, a.domain),
                          force_review=a.force_review),ensure_ascii=False,indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
