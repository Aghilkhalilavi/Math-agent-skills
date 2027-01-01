#!/usr/bin/env python3
"""Prepare a prospective 2x2 math-agent/skill feasibility plan; never run a model.

Input: exactly four fresh task descriptors, no solutions or rubric contents.
A trusted evaluator supplies the SHA-256 of their separate (hidden) rubric file.
"""
from __future__ import annotations
import argparse, hashlib, json, random, re, sys, unicodedata
from pathlib import Path
from typing import Any

CONDITIONS = ("model", "model_skill", "agent", "agent_skill")
CATEGORIES = ("calculation", "multistep", "proof", "refutation")
ROOT = Path(__file__).resolve().parent
DEV = ROOT / "benchmark_tasks.json"
MAX_TASK_BYTES = 100_000

def _digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def _unique(items):
    result = {}
    for key,value in items:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result

def _normalize(question: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", question).casefold().split())

def _read(path: Path) -> bytes:
    with path.open("rb") as f:
        raw = f.read(MAX_TASK_BYTES+1)
    if len(raw) > MAX_TASK_BYTES:
        raise ValueError("task file exceeds bounded size")
    return raw

def prepare(raw: bytes, development: list[dict[str,Any]], rubric_sha256: str, seed: int = 300) -> dict:
    if len(raw)>MAX_TASK_BYTES or not re.fullmatch(r"[a-f0-9]{64}", rubric_sha256):
        raise ValueError("bounded task data and a lowercase SHA-256 rubric digest required")
    if type(seed) is not int or not 0 <= seed <= 2**32-1:
        raise ValueError("seed must be an unsigned 32-bit integer")
    tasks = json.loads(raw, object_pairs_hook=_unique)
    if not isinstance(tasks,list) or len(tasks)!=4:
        raise ValueError("exactly four task descriptors required")
    dev_ids={t["id"] for t in development}
    dev_questions={_normalize(t["question"]) for t in development}
    ids=set(); questions=set(); cats=set(); panel=[]
    for t in tasks:
        if not isinstance(t,dict) or set(t)!={"id","question","domain","category","grading"}:
            raise ValueError("task fields must be id, question, domain, category, grading; no answers or rubric")
        ident=t["id"]; question=t["question"]; domain=t["domain"]
        category=t["category"]; grading=t["grading"]
        if not isinstance(ident,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}",ident) or ident in ids or ident in dev_ids:
            raise ValueError("unique new task ID required")
        if not isinstance(question,str) or not 1<=len(question.strip())<=12000:
            raise ValueError("nonempty bounded question required")
        normalized=_normalize(question)
        if normalized in questions or normalized in dev_questions:
            raise ValueError("normalized exact question overlap")
        if not isinstance(domain,str) or not 1<=len(domain.strip())<=80:
            raise ValueError("nonempty bounded domain label required")
        if category not in CATEGORIES or category in cats or grading not in ("exact","human"):
            raise ValueError("each category must occur once; grading exact or human")
        ids.add(ident); questions.add(normalized); cats.add(category)
        panel.append({"id":ident,"category":category,"grading":grading,
                      "domain":domain,"question_sha256":_digest(question.encode("utf-8"))})
    if cats!=set(CATEGORIES):
        raise ValueError("missing required categories")
    schedule=[{"task":t["id"],"repeat":repeat,"condition":condition}
              for t in panel for repeat in (1,2) for condition in CONDITIONS]
    random.Random(seed).shuffle(schedule)
    return {
        "status":"PLANNED_NOT_RUN", "plan_version":"1",
        "scope":"Feasibility only. Exact overlap check is not independent holdout adjudication.",
        "panel_sha256":_digest(raw), "hidden_rubric_sha256":rubric_sha256,
        "tasks":panel, "conditions":list(CONDITIONS), "repeats":2, "cells":len(schedule),
        "order_seed":seed, "order":schedule,
        "requirements_before_live_execution":[
            "Human review novelty and lock task/rubric hashes; preserve hidden answers.",
            "Specify model/checkpoint, budgets, data permissions, randomized order and new session per cell.",
            "Log actual activation/version/hash, provider usage, raw attempts, errors and stops.",
            "Mask conditions to evaluators; resolve disagreements, record unresolved separately.",
            "Use all assigned cells as denominator; no invented costs or token counts.",
            "Pre-specify repeat-aware analysis by paired task; descriptive pilot, no efficacy claim.",
            "Explicit user authorization for provider, budget and live execution."
        ],
        "not_run":True,"live_provider_calls":0,"results":None,
        "execution_support":"Plan only. Existing benchmark.py executes the fixed 32-task development panel, not this pilot."
    }

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tasks",type=Path,required=True)
    parser.add_argument("--rubric-sha256",required=True)
    parser.add_argument("--seed",type=int,default=300)
    a=parser.parse_args(argv)
    try:
        plan=prepare(_read(a.tasks),json.loads(_read(DEV)),a.rubric_sha256,a.seed)
        print(json.dumps(plan,ensure_ascii=False,indent=2))
        return 0
    except (OSError,ValueError,TypeError):
        print(json.dumps({"status":"INVALID_PLAN","error":"invalid task panel, duplicate/overlap, rubric digest or seed"}))
        return 2

if __name__=="__main__":
    sys.exit(main())
