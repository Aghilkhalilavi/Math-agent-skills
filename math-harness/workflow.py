#!/usr/bin/env python3
"""Operator-frozen, offline orchestration of existing Math Agent and Math Logician.

Three mutually exclusive execution modes: typed computation, encoded logic, or
synthetic provider fixture with actual skill routing, budgeted agent loop,
typed output binding and strict skeptical review. No live provider, Lean,
OCR, publishing, shell, autonomous memory promotion or process isolation.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

import harness as h
from agent_runtime import run as agent_run, Budget
from providers import Provider, ProviderError
from skill_router import select
from council import plan

sys.path.insert(0, str(h.ROOT / "math-logician" / "scripts"))
from judge import assess as logic_assess

VERSION = "1.1.0"
DOMAINS = {
    "rational_equation": "analysis", "radical_equation": "analysis",
    "range_reciprocal": "analysis", "parameter_multiple": "analysis",
    "nonadjacent_subsets": "general", "prime_conjecture": "proof",
    "change_basis": "linear", "linear_system": "linear",
    "polynomial_integral": "analysis", "implicit_curve": "geometry",
    "graph_geometry": "geometry",
}
assert set(DOMAINS) == set(h.ROUTES)
MODES = ("typed", "logic", "agent_fixture")
LOGIC_MODES = ("proof", "countermodel", "truth_table")
SUCCESS = ("TYPED_CERTIFICATE_ONLY", "ENCODED_ENTAILMENT_CHECKED",
           "ENCODED_COUNTERMODEL", "FIXTURE_REVIEWED_TYPED_ONLY")
STATUS = SUCCESS + ("NEEDS_MATH_REVIEW",)


def strict_logic_size(value):
    if len(h.canonical(value).encode("utf-8")) > 65536:
        raise ValueError("encoded logic input exceeds checker byte limit")


def _memory_path(record, expected, temp):
    if record is None:
        if expected is not None:
            raise ValueError("lesson digest without lesson input")
        return None
    if expected is None:
        raise ValueError("operator-frozen lesson digest required")
    frozen = h.freeze(record, expected)
    p = Path(temp) / "reviewed-lesson.json"
    h.write_new(p, h.canonical(frozen))
    return p


def execute(manifest, expected, *, evidence=None, evidence_sha256=None,
            lesson_record=None, lesson_sha256=None):
    """Freeze the operator's complete task before any solver/checker operation.

    Optional evidence is separately frozen. It cannot change the manifest's
    question, mode, task, job, or permissions. A fixture is not a trusted model.
    """
    m = h.freeze(manifest, expected)
    if not isinstance(m, dict) or type(m.get("mode")) is not str or m["mode"] not in MODES:
        raise ValueError("unknown workflow mode")
    mode = m["mode"]
    required = {"mode", "question", "task", "check"} if mode == "logic" else {"mode", "question", "job"}
    if set(m) != required:
        raise ValueError("unexpected workflow manifest fields")
    question = m["question"]
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 12000:
        raise ValueError("operator must supply original question")
    if mode == "logic":
        if type(m["check"]) is not str or m["check"] not in LOGIC_MODES:
            raise ValueError("unsupported logic check")
        strict_logic_size(m["task"])
        domain = "proof"
        task_hash = h.digest(m["task"])
        requires_evidence = m["check"] != "truth_table"
    else:
        job = m["job"]
        if not isinstance(job, dict) or type(job.get("kind")) is not str or job["kind"] not in DOMAINS:
            raise ValueError("unknown typed route")
        domain = DOMAINS[job["kind"]]
        task_hash = h.digest(job)
        requires_evidence = mode == "agent_fixture"
    if requires_evidence:
        if evidence is None or evidence_sha256 is None:
            raise ValueError("separate frozen evidence required")
        evidence = h.freeze(evidence, evidence_sha256)
    elif evidence is not None or evidence_sha256 is not None:
        raise ValueError("evidence is not accepted for this mode")
    if mode != "agent_fixture" and (lesson_record is not None or lesson_sha256 is not None):
        raise ValueError("reviewed reminder input is for agent fixture mode only")

    events = [{"stage": "INTAKE_LOCKED", "manifest_sha256": expected,
               "task_sha256": task_hash, "question_sha256": h.digest(question)}]
    selection = select(question, domain)
    council = plan(question, selection, force_review=(mode == "agent_fixture"))
    events.append({"stage": "COUNCIL_PLANNED", "status": council["status"],
                   "domain": domain, "selected_domains": list(selection.domains),
                   "procedures": list(selection.roles),
                   "scope": "Local selection/plan only; not seven executed agents."})

    if mode == "typed":
        result = h.run(m["job"], task_hash)
        status = result["status"]
        events.append({"stage": "TYPED_TOOL_COMPLETED", "status": result["result"]["status"],
                       "skill_runtime": result["result"]["skill_runtime"],
                       "certificate": result["result"].get("independent_certificate", {}).get("status")})
        execution_kind = "OFFLINE_TYPED"
    elif mode == "logic":
        check = m["check"]
        if evidence is not None:
            strict_logic_size(evidence)
        result = logic_assess(m["task"], certificate=evidence if check == "proof" else None,
                              countermodel=evidence if check == "countermodel" else None,
                              expected_task_sha256=task_hash)
        if result.get("task_sha256") != task_hash or result.get("operator_task_lock") != "MATCH":
            raise ValueError("logic task identity mismatch")
        semantic = result["semantic"]["status"]
        if result.get("integrity_status") == "CHECKER_CONFLICT":
            status = "NEEDS_MATH_REVIEW"
        elif check == "proof":
            status = "ENCODED_ENTAILMENT_CHECKED" if result["proof_status"] == "RULE_CHECKED" else "NEEDS_MATH_REVIEW"
        elif check == "countermodel":
            status = "ENCODED_COUNTERMODEL" if result.get("finite_model", {}).get("status") == "COUNTERMODEL" else "NEEDS_MATH_REVIEW"
        else:
            status = {"VALID_BY_TRUTH_TABLE": "ENCODED_ENTAILMENT_CHECKED",
                      "COUNTERMODEL": "ENCODED_COUNTERMODEL"}.get(semantic, "NEEDS_MATH_REVIEW")
        events.append({"stage": "ENCODED_LOGIC_CHECKED", "proof_status": result["proof_status"],
                       "semantic_status": semantic, "status": status})
        execution_kind = "OFFLINE_LOGIC"
    else:
        if not isinstance(evidence, list) or not 1 <= len(evidence) <= 8 or any(not isinstance(x, dict) for x in evidence):
            raise ValueError("fixture evidence must be 1..8 synthetic response objects")
        cursor = 0
        def transport(url, data, headers, timeout):
            nonlocal cursor
            if cursor >= len(evidence):
                raise ProviderError("synthetic fixture exhausted")
            item = evidence[cursor]
            cursor += 1
            return item
        # The provider is hard-coded and constructed only with the local transport.
        # Neither the manifest nor wire content can select a network endpoint.
        provider = Provider("openai", "synthetic-hierarchy-fixture", transport=transport)
        with tempfile.TemporaryDirectory() as temp:
            path = _memory_path(lesson_record, lesson_sha256, temp)
            result = agent_run(provider, question, "agent_skill", domain=domain,
                               budget=Budget(max_calls=6, max_tools=4, max_total_tokens=8192,
                                             max_output_tokens=1024, seconds=60),
                               lesson_store=path, trusted_job=m["job"], council=True,
                               require_binding=True, require_proof_review=True)
        if result.get("trusted_job_sha256") != task_hash or result.get("question_sha256") != h.digest(question):
            raise ValueError("agent input identity mismatch")
        good = (result.get("execution_kind") == "FIXTURE_TRANSPORT"
                and result.get("status") == "ANSWER_UNVERIFIED"
                and result.get("review_gate") == "PASSED_ADVISORY"
                and result.get("final_evidence", {}).get("status") == "TYPED_OUTPUT_MATCH"
                and result["final_evidence"].get("task_binding") == "OPERATOR_TYPED_JOB_MATCH"
                and result.get("usage", {}).get("total_tokens") is not None)
        status = "FIXTURE_REVIEWED_TYPED_ONLY" if good else "NEEDS_MATH_REVIEW"
        events.append({"stage": "FIXTURE_AGENT_EXECUTED", "status": result["status"],
                       "skill_loaded": result["skill_loaded"],
                       "selected_skills": result["selected_skills"],
                       "phases": [a["phase"] for a in result["attempts"]],
                       "review_gate": result["review_gate"], "evidence": result["final_evidence"]["status"]})
        execution_kind = "FIXTURE_TRANSPORT"

    events.append({"stage": "RELEASE_GATE", "status": status,
                   "general_proof_verified": False, "natural_language_correspondence_verified": False})
    return {"version": VERSION, "mode": mode, "manifest_sha256": expected,
            "task_sha256": task_hash, "question": question, "question_sha256": h.digest(question),
            "evidence_sha256": evidence_sha256, "lesson_sha256": lesson_sha256,
            "execution_kind": execution_kind, "live_model_calls": 0,
            "status": status, "events": events, "council_plan": council,
            "result": result, "automatic_memory_promotion": False,
            "scope": "Exact encoded task or synthetic reviewed fixture only; no natural-language correspondence or general theorem proof, no live model evaluation."}


def markdown(receipt):
    if (not isinstance(receipt, dict) or receipt.get("status") not in STATUS
            or not isinstance(receipt.get("manifest_sha256"), str)
            or not h.HEX.fullmatch(receipt["manifest_sha256"])):
        raise ValueError("invalid workflow receipt metadata")
    payload = json.dumps(receipt, ensure_ascii=False, indent=2, allow_nan=False)
    payload = payload.replace(chr(96), "\\u0060").replace("<", "\\u003c").replace(">", "\\u003e")
    fence = chr(96)*3
    return ("---\nkind: hierarchy-run\nstatus: " + receipt["status"] +
            "\nmanifest_sha256: " + receipt["manifest_sha256"] +
            "\n---\n\n# Scoped research workflow receipt\n\n"
            "Evidence only. No permission, automatic promotion or general proof.\n\n"
            + fence + "json\n" + payload + "\n" + fence + "\n")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest", type=Path)
    p.add_argument("--expected-sha256", required=True)
    p.add_argument("--evidence", type=Path)
    p.add_argument("--evidence-sha256")
    p.add_argument("--lesson-store", type=Path)
    p.add_argument("--lesson-sha256")
    p.add_argument("--output", type=Path)
    p.add_argument("--markdown", action="store_true", help="write scoped Markdown instead of JSON")
    a = p.parse_args(argv)
    try:
        if a.markdown and a.output is None:
            raise ValueError("Markdown requires a new output file")
        if bool(a.evidence) != bool(a.evidence_sha256) or bool(a.lesson_store) != bool(a.lesson_sha256):
            raise ValueError("each optional data file requires an independently frozen digest")
        r = execute(h.load(a.manifest), a.expected_sha256,
                    evidence=h.load(a.evidence) if a.evidence else None,
                    evidence_sha256=a.evidence_sha256,
                    lesson_record=h.load(a.lesson_store) if a.lesson_store else None,
                    lesson_sha256=a.lesson_sha256)
        if a.output:
            h.write_new(a.output, markdown(r) if a.markdown else json.dumps(r, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(r, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if r["status"] in SUCCESS else 3
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError, RecursionError, ProviderError) as err:
        print(json.dumps({"status":"BLOCKED", "reason":str(err)}, ensure_ascii=False))
        return 2

if __name__ == "__main__":
    sys.exit(main())
