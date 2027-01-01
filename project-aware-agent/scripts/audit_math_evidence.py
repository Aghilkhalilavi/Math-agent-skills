#!/usr/bin/env python3
"""Read-only structural audit of a mathematical claim/evidence projection.

Exit 0: structurally consistent. 1: invalid input. 2: structural findings.
No exit code is a mathematical proof or a source/checker authenticity decision.
"""
from __future__ import annotations

import argparse
from graphlib import CycleError, TopologicalSorter
import hashlib
import json
from pathlib import Path
import platform
import sys
from typing import Any

MAX_BYTES = 1_048_576
MAX_CLAIMS = 1000
MAX_EDGES = 5000
MAX_EVIDENCE = 5000
MAX_TEXT = 20_000
STATUSES = {
    "assumption", "verified_source", "proved", "refuted",
    "observation", "conjecture", "blocked",
}
KINDS = {"source", "proof", "formal_checker", "counterexample", "calculation", "observation"}
REQUIRED_KIND = {
    "verified_source": {"source"},
    "proved": {"proof", "formal_checker"},
    "refuted": {"counterexample"},
    "observation": {"calculation", "observation"},
}
ASSERTED = {"verified_source", "proved", "refuted"}
SCOPE = (
    "Structure and declared statuses only. Does not verify mathematical truth, "
    "proof bodies, source/checker authenticity, hypothesis matching, locator "
    "existence, numerical rigor, or counterexample validity."
)

EXAMPLE = {
    "claims": [
        {"id": "H", "statement": "x is real and x != 0.", "status": "assumption"},
        {"id": "L", "statement": "x/x = 1 under H.", "status": "proved",
         "depends_on": ["H"], "evidence": [{"kind": "proof", "locator": "example: algebraic cancellation in field"}]},
        {"id": "C", "statement": "x/x = 1 at x=2.", "status": "observation",
         "evidence": [{"kind": "calculation", "locator": "example: exact 2/2"}]},
    ],
    "targets": ["L"],
}


def pairs_no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_nonfinite(value: str) -> None:
    raise ValueError(f"nonfinite JSON value: {value}")


def string(value: Any, label: str, limit: int = MAX_TEXT) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{label} must be a nonblank string of at most {limit} characters")
    return value


def array(value: Any, label: str) -> list[Any]:
    if not isinstance(value, list):
        raise ValueError(f"{label} must be an array")
    return value


def identifier(value: Any, label: str) -> str:
    value = string(value, label, 160)
    if value != value.strip() or any(ord(char) < 32 for char in value):
        raise ValueError(f"{label} cannot contain surrounding whitespace or control characters")
    return value


def unique_ids(value: Any, label: str) -> list[str]:
    ids = [identifier(item, label) for item in array(value, label)]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{label} contains duplicate IDs")
    return ids


def audit(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict) or set(data) - {"claims", "targets"}:
        raise ValueError("input must be an object with claims and optional targets")
    rows = array(data.get("claims"), "claims")
    if not 1 <= len(rows) <= MAX_CLAIMS:
        raise ValueError(f"claims must contain 1..{MAX_CLAIMS} records")
    records: dict[str, dict[str, Any]] = {}
    graph: dict[str, tuple[str, ...]] = {}
    edge_count = evidence_count = 0
    findings: list[dict[str, Any]] = []
    missing_evidence: set[str] = set()
    for row in rows:
        allowed = {"id", "statement", "status", "depends_on", "evidence"}
        if not isinstance(row, dict) or set(row) - allowed:
            raise ValueError("each claim must be an object with documented fields only")
        cid = identifier(row.get("id"), "claim.id")
        if cid in records:
            raise ValueError(f"duplicate claim ID: {cid}")
        string(row.get("statement"), f"{cid}.statement")
        status = string(row.get("status"), f"{cid}.status", 40)
        if status not in STATUSES:
            raise ValueError(f"{cid}: unknown status {status}")
        deps = unique_ids(row.get("depends_on", []), f"{cid}.depends_on")
        edge_count += len(deps)
        if status == "assumption" and deps:
            raise ValueError(f"{cid}: assumptions must be explicit premises with no dependencies")
        evs = array(row.get("evidence", []), f"{cid}.evidence")
        evidence_count += len(evs)
        kinds: set[str] = set()
        for e in evs:
            if not isinstance(e, dict) or set(e) != {"kind", "locator"}:
                raise ValueError(f"{cid}: evidence requires exactly kind and locator")
            kind = string(e["kind"], f"{cid}.evidence.kind", 40)
            if kind not in KINDS:
                raise ValueError(f"{cid}: unknown evidence kind {kind}")
            string(e["locator"], f"{cid}.evidence.locator", 4000)
            kinds.add(kind)
        if status in REQUIRED_KIND and not (kinds & REQUIRED_KIND[status]):
            missing_evidence.add(cid)
            findings.append({"kind": "missing_evidence_kind", "claim": cid,
                             "required_one_of": sorted(REQUIRED_KIND[status])})
        records[cid] = row
        graph[cid] = tuple(sorted(deps))
    if edge_count > MAX_EDGES or evidence_count > MAX_EVIDENCE:
        raise ValueError("dependency/evidence count exceeds documented limit")
    targets = unique_ids(data.get("targets", []), "targets")
    unknown = (set(targets) | {dep for deps in graph.values() for dep in deps}) - set(records)
    if unknown:
        raise ValueError(f"unknown claim IDs: {sorted(unknown)}")

    try:
        # Sort keys and predecessors to make the structural result reproducible.
        order = list(TopologicalSorter({k: graph[k] for k in sorted(graph)}).static_order())
    except CycleError as exc:
        findings.append({"kind": "dependency_cycle", "witness": list(exc.args[1])})
        return {"status": "FINDINGS", "mathematical_validation": "NOT_PERFORMED", "acceptance": "REVIEW_REQUIRED", "acyclic": False, "scope": SCOPE,
                "claim_count": len(records), "dependency_count": edge_count, "findings": findings,
                "target_verdicts": {k: "unresolved_cyclic_graph" for k in sorted(targets)}}

    # "support" means only declared, structurally supported affirmative claims.
    support: dict[str, set[str]] = {}
    settled: dict[str, set[str]] = {}
    declared: dict[str, dict[str, Any]] = {}
    for cid in order:
        kind = records[cid]["status"]
        missing = sorted(dep for dep in graph[cid] if dep not in support)
        conditions = set().union(*(support[dep] for dep in graph[cid] if dep in support))
        if kind == "assumption":
            support[cid] = {cid}
            verdict = "declared_assumption"
            conditions = {cid}
        elif kind in ASSERTED:
            if missing:
                findings.append({"kind": "unsupported_assertion", "claim": cid,
                                 "unresolved_prerequisites": missing})
            if missing or cid in missing_evidence:
                verdict = "unsupported_declared_" + kind
            else:
                verdict = "declared_" + kind + ("_conditional" if conditions else "")
                settled[cid] = conditions
                if kind != "refuted":
                    support[cid] = conditions
        else:
            verdict = "declared_" + kind
        declared[cid] = {"status": kind, "assessment": verdict,
                         "assumptions": sorted(conditions),
                         "unresolved_prerequisites": missing}
    target_verdicts: dict[str, str] = {}
    for cid in sorted(targets):
        target_verdicts[cid] = declared[cid]["assessment"]
        if cid not in settled:
            findings.append({"kind": "unresolved_target", "claim": cid,
                             "assessment": declared[cid]["assessment"]})
    return {"status": "FINDINGS" if findings else "STRUCTURE_OK", "acyclic": True,
            "scope": SCOPE, "mathematical_validation": "NOT_PERFORMED",
            "acceptance": "REVIEW_REQUIRED" if any(r["status"] in ASSERTED for r in records.values()) else "NO_ASSERTED_CLAIM",
            "claim_count": len(records), "dependency_count": edge_count,
            "order": order, "declared_claims": declared, "target_verdicts": target_verdicts,
            "findings": findings}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=str, default="-", help="UTF-8 JSON file, or - for stdin")
    parser.add_argument("--example", action="store_true", help="print a demonstration request, not evaluation evidence")
    parser.add_argument("--require-verified", action="store_true", help="fail closed on any asserted proof/source/refutation; structural audit cannot verify them")
    args = parser.parse_args()
    if args.example:
        print(json.dumps(EXAMPLE, ensure_ascii=False, indent=2))
        return 0
    try:
        if args.input == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.input).open("rb") as f:
                raw = f.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError(f"input exceeds {MAX_BYTES} bytes")
        data = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs_no_duplicates,
                          parse_constant=reject_nonfinite)
        report = audit(data)
        report["input_sha256"] = hashlib.sha256(raw).hexdigest()
        report["python"] = platform.python_version()
        print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
        if report["status"] == "FINDINGS": return 2
        if args.require_verified and report["acceptance"] == "REVIEW_REQUIRED": return 3
        return 0
    except (OSError, UnicodeError, ValueError, TypeError, RecursionError) as exc:
        print(json.dumps({"status": "INVALID_INPUT", "scope": SCOPE, "error": str(exc)},
                         ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    sys.exit(main())
