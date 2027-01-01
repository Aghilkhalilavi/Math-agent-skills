#!/usr/bin/env python3
"""Offline proof blueprint: caller freezes a DAG; candidates supply certificates.

Only closed first-order sequents in the bundled checker's syntax are supported.
A successful result is conditional derivability under the declared premises,
not natural-language correspondence, premise truth or a formally verified kernel.
"""
from __future__ import annotations
import argparse
from graphlib import TopologicalSorter, CycleError
import hashlib
import json
import sys
import judge

MAX_CLAIMS = 16
MAX_GLOBAL_PREMISES = 16
SCOPE = ("Restricted closed first-order sequents. Every dependency must have "
         "a rule-checked certificate; all results are conditional on the "
         "operator-declared premises and the checker implementation. No "
         "automatic formalization, retrieval, Lean or premise-truth checking.")


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"),
                                    ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def fields(row, expected):
    judge.require(isinstance(row, dict) and set(row) == set(expected),
                  "unexpected or missing blueprint fields")


def prepare(blueprint):
    fields(blueprint, ("premises", "claims", "target"))
    premises = blueprint["premises"]
    rows = blueprint["claims"]
    judge.require(isinstance(premises, list) and len(premises) <= MAX_GLOBAL_PREMISES,
                  "global premise limit")
    judge.require(isinstance(rows, list) and 1 <= len(rows) <= MAX_CLAIMS,
                  "claim count limit")
    syntax = judge.Syntax()

    def closed(raw):
        parsed = syntax.parse(raw)
        judge.require(not judge.free_vars(parsed), "blueprint formulas must be closed")
        return raw

    for p in premises:
        closed(p)
    records = {}
    for row in rows:
        fields(row, ("id", "goal", "depends_on"))
        name = judge.identifier(row["id"])
        judge.require(name not in records, "duplicate claim identifier")
        closed(row["goal"])
        deps = row["depends_on"]
        judge.require(isinstance(deps, list) and len(deps) < MAX_CLAIMS,
                      "dependency count limit")
        for dep in deps:
            judge.identifier(dep)
        judge.require(len(deps) == len(set(deps)), "duplicate dependency")
        records[name] = row
    target = judge.identifier(blueprint["target"])
    judge.require(target in records, "unknown target")
    graph = {name: tuple(row["depends_on"]) for name, row in records.items()}
    judge.require(all(d in records for deps in graph.values() for d in deps),
                  "unknown dependency")
    try:
        order = tuple(TopologicalSorter(graph).static_order())
    except CycleError as err:
        raise judge.Rejected("cyclic claim dependency") from err
    ancestors = set()
    pending = [target]
    while pending:
        name = pending.pop()
        if name not in ancestors:
            ancestors.add(name)
            pending.extend(graph[name])
    judge.require(ancestors == set(records), "all claims must contribute to target")
    tasks = {}
    for name in order:
        row = records[name]
        tasks[name] = {"premises": premises + [records[d]["goal"] for d in graph[name]],
                       "goal": row["goal"]}
        judge.task_parse(tasks[name])
    return order, graph, tasks


def plan(blueprint):
    order, graph, tasks = prepare(blueprint)
    return {"status": "PLAN_ONLY", "blueprint_sha256": digest(blueprint),
            "target": blueprint["target"], "nodes": [
                {"id": name, "depends_on": list(graph[name]),
                 "task_sha256": judge.task_parse(tasks[name])[-1]}
                for name in order], "scope": SCOPE}


def check(blueprint, certificates, expected_blueprint_sha256):
    judge.require(isinstance(expected_blueprint_sha256, str) and
                  len(expected_blueprint_sha256) == 64 and
                  all(c in "0123456789abcdef" for c in expected_blueprint_sha256),
                  "independently pinned blueprint hash required")
    judge.require(digest(blueprint) == expected_blueprint_sha256,
                  "blueprint differs from operator-frozen hash")
    order, graph, tasks = prepare(blueprint)
    judge.require(isinstance(certificates, dict) and set(certificates) <= set(order),
                  "certificate map contains unknown claim IDs or is invalid")
    results = {}
    for name in order:
        task = tasks[name]
        task_digest = judge.task_parse(task)[-1]
        record = {"id": name, "depends_on": list(graph[name]),
                  "task_sha256": task_digest}
        blocked = [d for d in graph[name] if results[d]["status"] != "RULE_CHECKED"]
        if blocked:
            record.update(status="BLOCKED_DEPENDENCY", blocked_by=blocked)
        elif name not in certificates:
            record.update(status="MISSING_CERTIFICATE")
        elif certificates[name] is None:
            record.update(status="PROOF_REJECTED", finding="certificate cannot be null")
        else:
            result = judge.assess(task, certificates[name],
                                  expected_task_sha256=task_digest)
            record.update(status=result["proof_status"], semantic=result["semantic"],
                          proof_nodes_checked=result.get("proof_nodes_checked", 0))
            if result.get("integrity_status") == "CHECKER_CONFLICT":
                record["status"] = "CHECKER_CONFLICT"
            if "finding" in result:
                record["finding"] = result["finding"]
        results[name] = record
    checked = sum(r["status"] == "RULE_CHECKED" for r in results.values())
    # All nodes contribute to the target; fail closed even when the target
    # happens to have another valid proof not represented in this plan.
    result = {"status": "BLUEPRINT_RULE_CHECKED" if checked == len(order)
              else "BLUEPRINT_INCOMPLETE", "blueprint_sha256": expected_blueprint_sha256,
              "target": blueprint["target"], "checked_claims": checked,
              "total_claims": len(order), "nodes": list(results.values()), "scope": SCOPE}
    return result


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for command in ("plan", "check"):
        parser = sub.add_parser(command)
        parser.add_argument("--blueprint", required=True)
        if command == "check":
            parser.add_argument("--certificates", required=True)
            parser.add_argument("--expected-blueprint-sha256", required=True)
    args = p.parse_args(argv)
    try:
        blueprint = judge.strict_load(args.blueprint)
        if args.command == "plan":
            result = plan(blueprint)
        else:
            result = check(blueprint, judge.strict_load(args.certificates),
                           args.expected_blueprint_sha256)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["status"] in ("PLAN_ONLY", "BLUEPRINT_RULE_CHECKED") else 2
    except (judge.Rejected, OSError, ValueError, TypeError, RecursionError) as err:
        print(json.dumps({"status": "INVALID_INPUT", "finding": str(err)[:300]},
                         ensure_ascii=False))
        return 1


if __name__ == "__main__":
    sys.exit(main())
