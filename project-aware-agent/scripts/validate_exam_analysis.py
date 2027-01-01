#!/usr/bin/env python3
"""Validate an exam-question/tip registry and report measured review coverage.

This checks declared structure and cross-references. It does not solve questions,
authenticate an official key/source, inspect images, or prove scientific truth.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import stat
import sys
from collections import Counter
from pathlib import Path

MAX_BYTES = 16 * 1024 * 1024
MAX_ITEMS = 10_000
ACCESS = {
    "FULL_TEXT_REVIEWED", "SECTION_REVIEWED", "ABSTRACT_ONLY", "METADATA_ONLY",
    "USER_FILE_REVIEWED", "ACCESS_FAILED", "UNVERIFIED",
}
REVIEWED_ACCESS = {"FULL_TEXT_REVIEWED", "SECTION_REVIEWED", "USER_FILE_REVIEWED"}
CHECK = {"PASS", "PARTIAL", "NOT_RUN", "NOT_AVAILABLE", "BLOCKED"}
PASS = {"PASS"}
KEY = {"MATCH", "MISMATCH", "UNAVAILABLE", "NOT_CHECKED"}
DEFECT = {"NONE", "TYPO", "MISSING_ASSUMPTION", "AMBIGUOUS", "MULTIPLE_CORRECT", "NO_CORRECT", "SOURCE_CONFLICT"}
VERDICT = {"CORRECT", "INCORRECT", "UNRESOLVED"}
PRIORITY = {"GOLDEN", "FREQUENT", "SUPPLEMENTARY", "ADVANCED_TRAP"}
REVIEW_MODE = {"SEQUENTIAL_SELF_REVIEW", "SEPARATE_AGENT", "EXTERNAL_REVIEWER"}


def nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def words(value):
    return re.findall(r"[\w\u200c]+", value or "", flags=re.UNICODE)


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key: {key}")
        out[key] = value
    return out


def load_json(path):
    info = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(info.st_mode) or info.st_size > MAX_BYTES:
        raise ValueError("input must be a regular JSON file within the size limit")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle, object_pairs_hook=unique_object)


def validate(data):
    errors, warnings, blockers = [], [], []

    def err(where, message): errors.append(f"{where}: {message}")
    def warn(where, message): warnings.append(f"{where}: {message}")
    def block(where, message): blockers.append(f"{where}: {message}")
    def mapping(value, where):
        if not isinstance(value, dict): err(where, "must be an object"); return {}
        return value
    def sequence(value, where):
        if not isinstance(value, list): err(where, "must be an array"); return []
        if len(value) > MAX_ITEMS: err(where, "item limit exceeded"); return []
        return value
    def required(obj, fields, where):
        for field in fields:
            if field not in obj: err(where, f"missing field {field}")
    def check_id(value, where):
        if not nonblank(value) or not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", value): err(where, "invalid stable ID"); return False
        return True
    def ids(records, where):
        result = []
        for index, record in enumerate(records):
            item = mapping(record, f"{where}[{index}]"); value = item.get("id")
            if check_id(value, f"{where}[{index}].id"): result.append(value)
        for value, count in Counter(result).items():
            if count > 1: err(where, f"duplicate ID {value}")
        return set(result)

    if not isinstance(data, dict):
        return ["root: must be an object"], [], ["root: no coverage can be evaluated"], {}
    required(data, ["schema_version", "project", "sources", "questions", "tips", "topic_statistics", "review"], "root")
    if data.get("schema_version") != "1.0": err("schema_version", "must equal 1.0")
    project = mapping(data.get("project"), "project")
    required(project, ["exam", "subject", "audience", "syllabus_scope", "version"], "project")
    for field in ("exam", "subject", "audience", "syllabus_scope", "version"):
        if not nonblank(project.get(field)): err(f"project.{field}", "must be nonempty")

    sources = sequence(data.get("sources"), "sources")
    questions = sequence(data.get("questions"), "questions")
    tips = sequence(data.get("tips"), "tips")
    statistics = sequence(data.get("topic_statistics"), "topic_statistics")
    source_ids, question_ids, tip_ids, statistic_ids = ids(sources, "sources"), ids(questions, "questions"), ids(tips, "tips"), ids(statistics, "topic_statistics")

    for index, raw in enumerate(sources):
        where = f"sources[{index}]"; item = mapping(raw, where)
        required(item, ["id", "type", "title", "author_or_organization", "date_or_version", "locator", "access", "official", "limitations"], where)
        for field in ("type", "title", "author_or_organization", "locator"):
            if not nonblank(item.get(field)): err(f"{where}.{field}", "must be nonempty")
        if item.get("access") not in ACCESS: err(f"{where}.access", "invalid access status")
        if not isinstance(item.get("official"), bool): err(f"{where}.official", "must be boolean")
        if item.get("access") in REVIEWED_ACCESS and not nonblank(item.get("locator")): err(where, "reviewed source requires exact locator")

    stat_map = {}
    for index, raw in enumerate(statistics):
        where = f"topic_statistics[{index}]"; item = mapping(raw, where); stat_map[item.get("id")] = item
        required(item, ["id", "topic", "corpus_description", "included_scope", "numerator", "denominator", "question_ids"], where)
        for field in ("topic", "corpus_description", "included_scope"):
            if not nonblank(item.get(field)): err(f"{where}.{field}", "must be nonempty")
        numerator, denominator = item.get("numerator"), item.get("denominator")
        if not isinstance(numerator, int) or isinstance(numerator, bool) or numerator < 0: err(f"{where}.numerator", "must be a nonnegative integer")
        if not isinstance(denominator, int) or isinstance(denominator, bool) or denominator <= 0: err(f"{where}.denominator", "must be a positive integer")
        qids = sequence(item.get("question_ids"), f"{where}.question_ids")
        if len(qids) != len(set(qids)): err(f"{where}.question_ids", "must be unique")
        unknown = set(qids) - question_ids
        if unknown: err(f"{where}.question_ids", f"unknown questions: {sorted(unknown)}")
        if isinstance(numerator, int) and numerator != len(qids): err(where, "numerator must equal unique question_ids count")
        if isinstance(numerator, int) and isinstance(denominator, int) and numerator > denominator: err(where, "numerator exceeds denominator")

    coverage_fields = ("structural", "independently_solved", "scientific_review", "source_validated", "official_key_checked")
    coverage_counts = {field: Counter() for field in coverage_fields}
    defect_counts = Counter(); topic_counts = Counter()
    for index, raw in enumerate(questions):
        where = f"questions[{index}]"; q = mapping(raw, where)
        required(q, ["id", "year", "number", "topic", "subtopic", "original", "transcription", "solution", "option_analysis", "designer_trap", "golden_tip", "generalization", "counterexample_or_mental_model", "reference_ids", "official_key", "defect", "coverage"], where)
        for field in ("year", "number", "topic", "subtopic"):
            if not nonblank(q.get(field)): err(f"{where}.{field}", "must be nonempty text")
        if nonblank(q.get("topic")): topic_counts[q["topic"]] += 1
        original = mapping(q.get("original"), f"{where}.original")
        required(original, ["text", "asset_ref", "options"], f"{where}.original")
        if not nonblank(original.get("text")): err(f"{where}.original.text", "must preserve the question text")
        options = sequence(original.get("options"), f"{where}.original.options")
        option_ids = []
        if len(options) < 2: err(f"{where}.original.options", "at least two options required")
        for oi, raw_option in enumerate(options):
            option = mapping(raw_option, f"{where}.original.options[{oi}]"); required(option, ["id", "text"], f"{where}.original.options[{oi}]")
            if check_id(option.get("id"), f"{where}.original.options[{oi}].id"): option_ids.append(option["id"])
            if not nonblank(option.get("text")): err(f"{where}.original.options[{oi}].text", "must be nonempty")
        if len(option_ids) != len(set(option_ids)): err(f"{where}.original.options", "duplicate option ID")

        transcription = mapping(q.get("transcription"), f"{where}.transcription")
        required(transcription, ["status", "method", "notes"], f"{where}.transcription")
        if transcription.get("status") not in CHECK: err(f"{where}.transcription.status", "invalid status")
        if transcription.get("status") == "PASS" and (not nonblank(original.get("asset_ref")) or not nonblank(transcription.get("method"))): err(f"{where}.transcription", "PASS requires asset_ref and observed method")

        solution = mapping(q.get("solution"), f"{where}.solution")
        required(solution, ["answer", "method_clue", "quick", "detailed", "independent_status"], f"{where}.solution")
        for field in ("answer", "method_clue", "quick", "detailed"):
            if not nonblank(solution.get(field)): err(f"{where}.solution.{field}", "must be nonempty")
        if solution.get("independent_status") not in CHECK: err(f"{where}.solution.independent_status", "invalid status")
        quick_words, detailed_words = len(words(solution.get("quick"))), len(words(solution.get("detailed")))
        if quick_words and detailed_words and quick_words >= detailed_words: err(f"{where}.solution", "quick solution must be shorter than detailed solution")

        analyses = sequence(q.get("option_analysis"), f"{where}.option_analysis")
        analysis_ids, correct = [], []
        for ai, raw_analysis in enumerate(analyses):
            item = mapping(raw_analysis, f"{where}.option_analysis[{ai}]")
            required(item, ["option_id", "verdict", "reasoning"], f"{where}.option_analysis[{ai}]")
            option_id = item.get("option_id"); analysis_ids.append(option_id)
            if item.get("verdict") not in VERDICT: err(f"{where}.option_analysis[{ai}].verdict", "invalid verdict")
            if item.get("verdict") == "CORRECT": correct.append(option_id)
            if not nonblank(item.get("reasoning")): err(f"{where}.option_analysis[{ai}].reasoning", "must be nonempty")
        if len(analysis_ids) != len(set(analysis_ids)): err(f"{where}.option_analysis", "duplicate option analysis")
        if set(analysis_ids) != set(option_ids): err(f"{where}.option_analysis", "must analyze every and only displayed option")

        defect = mapping(q.get("defect"), f"{where}.defect")
        required(defect, ["status", "original_reading", "issue", "proposed_corrected_reading", "impact"], f"{where}.defect")
        defect_status = defect.get("status"); defect_counts[defect_status] += 1
        if defect_status not in DEFECT: err(f"{where}.defect.status", "invalid defect status")
        if defect_status != "NONE":
            for field in ("original_reading", "issue", "proposed_corrected_reading", "impact"):
                if not nonblank(defect.get(field)): err(f"{where}.defect.{field}", "required for defective question")
        if defect_status == "NONE" and len(correct) != 1: err(f"{where}.option_analysis", "nondefective question must have exactly one correct option")
        if defect_status == "MULTIPLE_CORRECT" and len(correct) < 2: err(f"{where}.option_analysis", "multiple-correct defect requires at least two correct options")
        if defect_status == "NO_CORRECT" and correct: err(f"{where}.option_analysis", "no-correct defect cannot mark an option correct")
        if defect_status == "NONE" and correct and solution.get("answer") != correct[0]: err(f"{where}.solution.answer", "does not match correct option analysis")

        key = mapping(q.get("official_key"), f"{where}.official_key")
        required(key, ["status", "answer", "source_id", "explanation"], f"{where}.official_key")
        if key.get("status") not in KEY: err(f"{where}.official_key.status", "invalid status")
        if key.get("status") in {"MATCH", "MISMATCH"}:
            if key.get("source_id") not in source_ids: err(f"{where}.official_key.source_id", "verified key comparison requires known source")
            else:
                source = next((x for x in sources if isinstance(x, dict) and x.get("id") == key.get("source_id")), {})
                if not source.get("official") or source.get("access") not in REVIEWED_ACCESS: err(f"{where}.official_key", "key source must be official and actually reviewed")
            if not nonblank(key.get("answer")): err(f"{where}.official_key.answer", "required for compared key")
        if key.get("status") == "MATCH" and key.get("answer") != solution.get("answer"): err(f"{where}.official_key", "MATCH answers disagree")
        if key.get("status") == "MISMATCH" and (key.get("answer") == solution.get("answer") or not nonblank(key.get("explanation"))): err(f"{where}.official_key", "MISMATCH requires different answer and scientific explanation")

        references = sequence(q.get("reference_ids"), f"{where}.reference_ids")
        if len(references) != len(set(references)): err(f"{where}.reference_ids", "must be unique")
        unknown_refs = set(references) - source_ids
        if unknown_refs: err(f"{where}.reference_ids", f"unknown sources: {sorted(unknown_refs)}")
        for field in ("designer_trap", "golden_tip", "generalization"):
            if not nonblank(q.get(field)): err(f"{where}.{field}", "must be nonempty")

        coverage = mapping(q.get("coverage"), f"{where}.coverage")
        required(coverage, [*coverage_fields, "defect_resolution", "needs_followup"], f"{where}.coverage")
        for field in coverage_fields:
            status = coverage.get(field); coverage_counts[field][status] += 1
            if status not in CHECK: err(f"{where}.coverage.{field}", "invalid status")
        if coverage.get("defect_resolution") not in {"NOT_APPLICABLE", "PROPOSED", "VERIFIED", "UNRESOLVED"}: err(f"{where}.coverage.defect_resolution", "invalid status")
        if not isinstance(coverage.get("needs_followup"), bool): err(f"{where}.coverage.needs_followup", "must be boolean")
        if coverage.get("structural") == "PASS" and (transcription.get("status") != "PASS" or set(analysis_ids) != set(option_ids)): err(f"{where}.coverage.structural", "PASS conflicts with transcription/option records")
        if coverage.get("independently_solved") == "PASS" and solution.get("independent_status") != "PASS": err(f"{where}.coverage.independently_solved", "PASS conflicts with solution record")
        if coverage.get("source_validated") == "PASS" and (not references or not all(next((x for x in sources if isinstance(x, dict) and x.get("id") == ref), {}).get("access") in REVIEWED_ACCESS for ref in references)): err(f"{where}.coverage.source_validated", "PASS requires reviewed references")
        expected_key = "PASS" if key.get("status") in {"MATCH", "MISMATCH"} else "NOT_AVAILABLE" if key.get("status") == "UNAVAILABLE" else None
        if expected_key and coverage.get("official_key_checked") != expected_key: err(f"{where}.coverage.official_key_checked", f"must be {expected_key} for key status")
        if defect_status == "NONE" and coverage.get("defect_resolution") != "NOT_APPLICABLE": err(f"{where}.coverage.defect_resolution", "must be NOT_APPLICABLE without defect")
        if defect_status != "NONE" and coverage.get("defect_resolution") == "NOT_APPLICABLE": err(f"{where}.coverage.defect_resolution", "defect requires resolution status")

        for field in coverage_fields:
            if coverage.get(field) not in PASS and not (field == "official_key_checked" and coverage.get(field) == "NOT_AVAILABLE"):
                block(where, f"{field} not complete")
        if coverage.get("needs_followup") is True: block(where, "follow-up remains")
        if defect_status != "NONE" and coverage.get("defect_resolution") != "VERIFIED": block(where, "defect resolution not verified")

    for index, raw in enumerate(tips):
        where = f"tips[{index}]"; tip = mapping(raw, where)
        required(tip, ["id", "title", "statement", "assumptions", "short_justification", "exam_use", "example", "trap_or_counterexample", "reference_ids", "question_ids", "priority", "classification", "frequency_stat_id"], where)
        for field in ("title", "statement", "assumptions", "short_justification", "exam_use", "example", "trap_or_counterexample"):
            if not nonblank(tip.get(field)): err(f"{where}.{field}", "must be nonempty")
        refs = sequence(tip.get("reference_ids"), f"{where}.reference_ids"); qids = sequence(tip.get("question_ids"), f"{where}.question_ids")
        if set(refs) - source_ids: err(f"{where}.reference_ids", "contains unknown sources")
        if set(qids) - question_ids: err(f"{where}.question_ids", "contains unknown questions")
        if len(refs) != len(set(refs)) or len(qids) != len(set(qids)): err(where, "references/question IDs must be unique")
        if not refs and not qids: err(where, "tip requires source or originating question evidence")
        if tip.get("priority") not in PRIORITY: err(f"{where}.priority", "invalid priority")
        if tip.get("classification") not in {"NEW", "EXTEND", "CORRECT", "EXAMPLE", "CROSS_REFERENCE", "DUPLICATE", "IRRELEVANT", "NEEDS_VALIDATION"}: err(f"{where}.classification", "invalid value")
        frequency = tip.get("frequency_stat_id")
        if tip.get("priority") == "FREQUENT":
            if frequency not in statistic_ids: err(f"{where}.frequency_stat_id", "FREQUENT requires measured statistic")
            elif set(qids) != set(stat_map[frequency].get("question_ids", [])): err(where, "frequent tip question IDs must equal statistic evidence")
        elif frequency not in ("", None) and frequency not in statistic_ids: err(f"{where}.frequency_stat_id", "unknown statistic")

    review = mapping(data.get("review"), "review")
    required(review, ["mode", "author_pass", "skeptical_review", "repair_retest", "final_handout_review", "limitations"], "review")
    if review.get("mode") not in REVIEW_MODE: err("review.mode", "invalid mode")
    for field in ("author_pass", "skeptical_review", "repair_retest", "final_handout_review"):
        if review.get(field) not in CHECK: err(f"review.{field}", "invalid status")
        if review.get(field) != "PASS": block("review", f"{field} not complete")

    total = len(questions)
    ratios = {}
    for field in coverage_fields:
        passed = coverage_counts[field]["PASS"] + (coverage_counts[field]["NOT_AVAILABLE"] if field == "official_key_checked" else 0)
        ratios[field] = {"complete": passed, "total": total, "ratio": passed / total if total else None, "status_counts": dict(sorted(coverage_counts[field].items()))}
    if not questions: block("questions", "no questions recorded")
    if not tips: warn("tips", "no extracted tips recorded")
    report = {
        "status": "FAIL" if errors else "PARTIAL" if blockers else "PASS",
        "question_count": total,
        "tip_count": len(tips),
        "source_count": len(sources),
        "topic_statistics_count": len(statistics),
        "coverage": ratios,
        "topic_counts": dict(sorted(topic_counts.items())),
        "defect_counts": dict(sorted((str(k), v) for k, v in defect_counts.items())),
        "errors": errors,
        "warnings": warnings,
        "strict_blockers": blockers,
        "limitations": "Structural/declared-record validation only; no source authentication, image comparison, independent solving, scientific proof, official-key verification, frequency sampling audit, or visual review performed by this script.",
    }
    return errors, warnings, blockers, report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path)
    parser.add_argument("--strict", action="store_true", help="fail unless declared review coverage is complete")
    parser.add_argument("--report", type=Path, help="fresh JSON report path; never overwrites")
    args = parser.parse_args()
    try:
        data = load_json(args.registry)
        errors, _, blockers, report = validate(data)
        output = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.report:
            if args.report.resolve() == args.registry.resolve(): raise ValueError("report must not overwrite registry")
            with args.report.open("x", encoding="utf-8") as handle: handle.write(output)
        print(output, end="")
        return 1 if errors or (args.strict and blockers) else 0
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr); return 2


if __name__ == "__main__":
    raise SystemExit(main())
