#!/usr/bin/env python3
"""Read-only, bounded research-run accounting. Does not run models or verify proofs."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

MAX_BYTES = 1_048_576
MAX_ATTEMPTS = 1000
OUTCOMES = {"FAILED", "ABSTAINED", "DRAFT", "CLAIMED_PROOF", "CLAIMED_REFUTATION"}
EVIDENCE = {"proof_draft", "formal_checker_report", "independent_review_report", "counterexample_report"}
SCOPE = ("Structural audit of caller-reported attempts and usage only; no model, Lean, "
         "proof verification, price calculation, evidence authentication or runtime budget enforcement.")

def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out

def reject_constant(value):
    raise ValueError(f"nonfinite JSON: {value}")

def integer(value, label, lo=0, hi=10**12):
    if type(value) is not int or not lo <= value <= hi:
        raise ValueError(f"{label}: expected integer {lo}..{hi}")
    return value

def text(value, label, limit=4000):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{label}: expected nonblank text <= {limit} chars")
    return value

def fields(obj, required, optional=()):
    if not isinstance(obj, dict) or set(obj) - (set(required) | set(optional)) or set(required) - set(obj):
        raise ValueError(f"expected fields {sorted(required)} and optional {sorted(optional)}")

def audit(data: Any) -> dict[str, Any]:
    fields(data, ["problem_id", "statement", "budget", "attempts"])
    problem = text(data["problem_id"], "problem_id", 160)
    text(data["statement"], "statement", 20_000)
    budget = data["budget"]
    fields(budget, ["max_attempts", "max_total_tokens"])
    max_attempts = integer(budget["max_attempts"], "max_attempts", 1, MAX_ATTEMPTS)
    max_tokens = integer(budget["max_total_tokens"], "max_total_tokens", 1)
    attempts = data["attempts"]
    if not isinstance(attempts, list) or len(attempts) > MAX_ATTEMPTS:
        raise ValueError("attempts must be an array of at most 1000 rows")
    seen_ids, routes = set(), {}
    unknown, duplicates, claimed, missing = [], [], [], []
    measured_in = measured_out = local = 0
    outcomes = {o: 0 for o in sorted(OUTCOMES)}
    for row in attempts:
        fields(row, ["id","route","input_state_sha256","outcome","usage","evidence"], ["repetition_reason"])
        aid = text(row["id"], "attempt id", 160)
        if aid in seen_ids:
            raise ValueError(f"duplicate attempt id: {aid}")
        seen_ids.add(aid)
        route = text(row["route"],"route")
        state = text(row["input_state_sha256"],"input_state_sha256",64)
        if not re.fullmatch(r"[0-9a-f]{64}", state):
            raise ValueError("input_state_sha256 must be lowercase SHA-256")
        if "repetition_reason" in row:
            text(row["repetition_reason"],"repetition_reason")
        key = (" ".join(route.casefold().split()),state)
        if key in routes and not row.get("repetition_reason"):
            duplicates.append({"attempt":aid,"earlier":routes[key],"scope":"exact normalized route and supplied state hash; not semantic equivalence"})
        routes.setdefault(key,aid)
        outcome = text(row["outcome"],"outcome",40)
        if outcome not in OUTCOMES:
            raise ValueError("unknown attempt outcome")
        outcomes[outcome] += 1
        usage = row["usage"]
        fields(usage,["status","input_tokens","output_tokens"],["locator"])
        status = text(usage["status"],"usage.status",40)
        if status == "MEASURED":
            measured_in += integer(usage["input_tokens"], "input_tokens")
            measured_out += integer(usage["output_tokens"], "output_tokens")
            text(usage.get("locator"), "provider usage locator")
        elif status in {"UNKNOWN","LOCAL_NO_LLM"}:
            if usage["input_tokens"] is not None or usage["output_tokens"] is not None:
                raise ValueError("UNKNOWN/LOCAL_NO_LLM require null token counts, never estimated zeros")
            if status == "UNKNOWN":
                unknown.append(aid)
            else:
                local += 1
        else:
            raise ValueError("unknown usage status")
        evs = row["evidence"]
        if not isinstance(evs,list) or len(evs)>50:
            raise ValueError("evidence must be an array of at most 50 records")
        kinds = set()
        for ev in evs:
            fields(ev,["kind","locator"])
            k = text(ev["kind"],"evidence kind",40)
            if k not in EVIDENCE:
                raise ValueError("unknown evidence kind")
            text(ev["locator"],"evidence locator")
            kinds.add(k)
        if outcome.startswith("CLAIMED_"):
            claimed.append(aid)
            allowed = ({"proof_draft","formal_checker_report","independent_review_report"}
                       if outcome == "CLAIMED_PROOF" else {"counterexample_report","formal_checker_report","independent_review_report"})
            if not (allowed & kinds):
                missing.append(aid)
    measured = measured_in + measured_out
    if len(attempts)>max_attempts or measured>max_tokens:
        budget_status = "EXCEEDED"
    elif len(attempts)==max_attempts or measured==max_tokens:
        # Even with unknown usage, an exhausted lower bound or attempts limit requires stopping.
        budget_status = "AT_LIMIT"
    elif unknown:
        budget_status = "UNKNOWN"
    else:
        budget_status = "WITHIN_RECORDED_LIMIT"
    if budget_status in {"EXCEEDED","AT_LIMIT"}:
        action = "STOP_BUDGET"
    elif unknown:
        action = "STOP_UNKNOWN_USAGE"
    elif claimed:
        action = "REVIEW_PROOF_CLAIM"
    elif duplicates:
        action = "REVIEW_DUPLICATE_ROUTE"
    else:
        action = "CONTINUE_WITHIN_RECORDED_BUDGET"
    return {"scope":SCOPE,"problem_id":problem,"attempt_count":len(attempts),"outcomes":outcomes,
            "reported_input_tokens":measured_in,"reported_output_tokens":measured_out,
            "reported_tokens_lower_bound":measured,"unknown_usage_attempts":unknown,
            "local_no_llm_attempts":local,"budget_status":budget_status,
            "remaining_tokens":None if unknown else max(0,max_tokens-measured),
            "potential_duplicate_attempts":duplicates,"proof_claim_attempts":claimed,
            "claims_missing_declared_evidence":missing,"proof_validation":"NOT_PERFORMED","usage_authentication":"NOT_PERFORMED",
            "recommended_action":action,"usd_cost":None}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input",type=Path)
    parser.add_argument("--require-authenticated",action="store_true",help="fail closed on reported MEASURED usage; this diagnostic cannot authenticate provider records")
    args=parser.parse_args(argv)
    try:
        with args.input.open("rb") as f:
            raw=f.read(MAX_BYTES+1)
        if len(raw)>MAX_BYTES:
            raise ValueError("input exceeds 1 MiB")
        data=json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique,parse_constant=reject_constant)
        report=audit(data)
        report["input_sha256"]=hashlib.sha256(raw).hexdigest()
        print(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False))
        if report["recommended_action"] != "CONTINUE_WITHIN_RECORDED_BUDGET": return 2
        if args.require_authenticated and any(x["usage"]["status"] == "MEASURED" for x in data["attempts"]): return 3
        return 0
    except (OSError,ValueError,TypeError,UnicodeError,RecursionError) as e:
        print(json.dumps({"scope":SCOPE,"status":"INVALID_INPUT","error":str(e)},ensure_ascii=False))
        return 1

if __name__=="__main__":
    sys.exit(main())
