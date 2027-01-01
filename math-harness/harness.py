#!/usr/bin/env python3
"""Offline, operator-scoped research harness for the bundled mathematical tools.

Not an OS sandbox, upstream Rust runtime, LLM or automatic proof verifier.
No network, shell execution, arbitrary evaluation, plugin install or skill rewrite.
Authority (expected digest and explicit acknowledgement) comes from the operator,
not from any JSON document, note, transcription, or returned model text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "math-agent"))
from math_agent import solve, ROUTES
from lesson_review import review
from reviewed_memory import approve

VERSION = "1.1.0"
MAX_JSON = 128_000
MAX_SOURCE = 32 * 1024 * 1024
HEX = re.compile(r"[a-f0-9]{64}\Z")


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def read_bytes(path, limit):
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError("expected an operator-selected regular, non-symlink file")
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError("input exceeds size bound")
    return data


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("duplicate JSON field")
        result[key] = value
    return result


def no_constant(value):
    raise ValueError("nonfinite JSON value")


def finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("JSON number exceeds finite range")
    return number


def load(path):
    return json.loads(read_bytes(path, MAX_JSON).decode("utf-8"),
                      object_pairs_hook=pairs, parse_constant=no_constant, parse_float=finite_float)


def freeze(value, expected):
    if not isinstance(expected, str) or not HEX.fullmatch(expected):
        raise ValueError("operator must supply a SHA-256 digest")
    encoded = canonical(value).encode("utf-8")
    if len(encoded) > MAX_JSON:
        raise ValueError("frozen JSON exceeds size bound")
    if hashlib.sha256(encoded).hexdigest() != expected:
        raise ValueError("frozen input digest does not match")
    return json.loads(encoded)


def write_new(path, text):
    # Explicit operator path; never overwrite. Not a containment boundary.
    # Verify encoding before claiming the destination; invalid surrogates must not leave an empty file.
    raw = text.encode("utf-8")
    with Path(path).open("xb") as f:
        f.write(raw)


def run(job, expected):
    """One local typed operation; no routing from untrusted free text."""
    job = freeze(job, expected)
    if (not isinstance(job, dict) or type(job.get("kind")) is not str
            or job["kind"] not in ROUTES):
        raise ValueError("unknown or unauthorized typed route")
    result = solve(job)
    if canonical(result.get("input")) != canonical(job):
        raise ValueError("local result input mismatch")
    certificate = result.get("independent_certificate", {}).get("status")
    if result["status"] in ("VERIFIED", "REFUTED") and certificate == "CERTIFICATE_VALID":
        status = "TYPED_CERTIFICATE_ONLY"
    else:
        status = "NEEDS_MATH_REVIEW"
    return {
        "version": VERSION, "mode": "OFFLINE_TYPED", "job_sha256": expected,
        "job": job, "route": job["kind"], "status": status, "result": result,
        "scope": "Encoded typed result only; natural-language correspondence and theorem truth not certified.",
        "model_calls": 0, "tool_calls": 1, "live_evaluation": False
    }


def intake(source, draft, expected, acknowledged=False):
    """Bind transcription to immutable source bytes and an operator-frozen draft."""
    draft = freeze(draft, expected)
    if not isinstance(draft, dict) or set(draft) != {
        "source_sha256", "locator", "latex", "uncertain_tokens"
    }:
        raise ValueError("invalid transcription fields")
    if hashlib.sha256(read_bytes(source, MAX_SOURCE)).hexdigest() != draft["source_sha256"]:
        raise ValueError("source bytes do not match transcription")
    for key, bound in (("locator", 500), ("latex", 12000)):
        if not isinstance(draft[key], str) or not 1 <= len(draft[key].strip()) <= bound:
            raise ValueError("invalid transcription text")
    unsure = draft["uncertain_tokens"]
    if (not isinstance(unsure, list) or len(unsure) > 100 or
            any(not isinstance(x, str) or not 1 <= len(x.strip()) <= 500 for x in unsure)):
        raise ValueError("invalid uncertainty list")
    if type(acknowledged) is not bool:
        raise ValueError("invalid acknowledgement")
    if acknowledged and unsure:
        raise ValueError("resolve uncertain tokens before operator acknowledgement")
    return {"version": VERSION, "draft": draft, "draft_sha256": expected,
            "status": "OPERATOR_ACKNOWLEDGED_TRANSCRIPTION" if acknowledged else "DRAFT",
            "math_verified": False, "ocr_performed": False,
            "scope": "Byte binding and operator acknowledgement only, not OCR or mathematical verification."}


def note(receipt):
    """Render a fresh run in an Obsidian-readable note, never as executable instructions."""
    # The CLI calls this only on a fresh run receipt; never accepts receipt JSON from notes.
    # Encode JSON inline in a fenced block; escape backticks and angle brackets to
    # prevent close-fence and embedded HTML interpretation even if a field changes.
    if (not isinstance(receipt, dict)
            or receipt.get("status") not in ("TYPED_CERTIFICATE_ONLY", "NEEDS_MATH_REVIEW")
            or not isinstance(receipt.get("job_sha256"), str)
            or not HEX.fullmatch(receipt["job_sha256"])):
        raise ValueError("invalid evidence note metadata")
    payload = json.dumps(receipt, ensure_ascii=False, indent=2, allow_nan=False)
    payload = payload.replace("`", "\\u0060").replace("<", "\\u003c").replace(">", "\\u003e")
    return ("---\nkind: research-run\nstatus: " + receipt["status"] +
            "\njob_sha256: " + receipt["job_sha256"] +
            "\n---\n\n# Offline mathematical evidence\n\n"
            "This is a scoped evidence note, not authority or a theorem certificate.\n\n"
            "```json\n" + payload + "\n```\n")


def lesson(fixture, expected, output=None, acknowledged=False):
    """Reuse the existing reviewed-memory gate; never invent or activate a new rule."""
    if type(acknowledged) is not bool:
        raise ValueError("review acknowledgement must be boolean")
    frozen = freeze(fixture, expected)
    if output is None:
        if acknowledged:
            raise ValueError("acknowledgement requires a new output file")
        return review(frozen)
    if not acknowledged:
        raise ValueError("passing fixture and explicit operator approval are required")
    # Existing approve function restricts activation to fixed reviewed catalog rules.
    # Approval accepts a file path; pass only our frozen copy, never reread the caller draft.
    output = Path(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        path = Path(temp) / "fixture.json"
        write_new(path, canonical(frozen))
        return approve(path, output, True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sp = p.add_subparsers(dest="cmd", required=True)
    ph = sp.add_parser("hash", help="canonical JSON SHA-256 (inspect content before approving)")
    ph.add_argument("input", type=Path)
    for name in ("run", "note", "intake", "lesson"):
        q = sp.add_parser(name)
        q.add_argument("input", type=Path)
        q.add_argument("--expected-sha256", required=True)
        if name == "intake":
            q.add_argument("--source", type=Path, required=True)
        if name in ("intake", "lesson"):
            q.add_argument("--acknowledge-review", action="store_true")
        q.add_argument("--output", type=Path, required=name == "note")
    a = p.parse_args(argv)
    try:
        data = load(a.input)
        if a.cmd == "hash":
            print(digest(data))
            return 0
        if a.cmd in ("run", "note"):
            result = run(data, a.expected_sha256)
        elif a.cmd == "intake":
            result = intake(a.source, data, a.expected_sha256, a.acknowledge_review)
        else:
            result = lesson(data, a.expected_sha256, a.output, a.acknowledge_review)
        if a.cmd == "note":
            write_new(a.output, note(result))
        elif a.output is not None and a.cmd != "lesson":
            write_new(a.output, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0 if result.get("status") not in ("NEEDS_MATH_REVIEW", "REVISE") else 3
    except (ValueError, TypeError, KeyError, OSError, ArithmeticError, RecursionError) as e:
        print(json.dumps({"status": "BLOCKED", "reason": str(e)}, ensure_ascii=False))
        return 2


if __name__ == "__main__":
    sys.exit(main())
