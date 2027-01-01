#!/usr/bin/env python3
"""Validate research-register CSV structure, not the truth of sources or claims."""
from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path

REQUIRED = [
    "source_id", "source_type", "title", "authors_or_editors", "year",
    "canonical_url_or_file_ref", "discovery_platform", "access_date",
    "access_status", "evidence_location_page_section", "claim_supported", "decision",
]
ALLOWED = {
    "DISCOVERED", "METADATA_VERIFIED", "ABSTRACT_ONLY", "PREVIEW_ONLY",
    "FULL_TEXT_REVIEWED", "USER_FILE_REVIEWED", "NOT_AVAILABLE", "EXCLUDED",
}
DECISIONS = {"INCLUDE", "BACKGROUND", "EXCLUDE", "NEEDS_CHECK"}
FULL_REVIEW = {"FULL_TEXT_REVIEWED", "USER_FILE_REVIEWED"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv_file", type=Path)
    args = ap.parse_args()
    if not args.csv_file.is_file():
        print(f"ERROR: file not found: {args.csv_file}", file=sys.stderr)
        return 2

    try:
        with args.csv_file.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, strict=True)
            headers = reader.fieldnames
            if not headers:
                print("ERROR: missing CSV header", file=sys.stderr)
                return 2
            duplicate_headers = sorted({name for name in headers if headers.count(name) > 1})
            if duplicate_headers:
                print("ERROR: duplicate columns: " + ", ".join(duplicate_headers), file=sys.stderr)
                return 2
            missing = [field for field in REQUIRED if field not in headers]
            if missing:
                print("ERROR: missing columns: " + ", ".join(missing), file=sys.stderr)
                return 2

            rows: list[tuple[int, dict]] = []
            malformed_rows: list[tuple[int, str]] = []
            for row in reader:
                line = reader.line_num
                if None in row:
                    malformed_rows.append((line, "extra fields found beyond the header"))
                if any(value is None for value in row.values()):
                    malformed_rows.append((line, "missing fields; row has fewer columns than header"))
                if any((value or "").strip() for key, value in row.items() if key is not None):
                    rows.append((line, row))
    except (OSError, UnicodeError, csv.Error) as exc:
        print(f"ERROR: unable to read CSV: {exc}", file=sys.stderr)
        return 2

    if not rows and not malformed_rows:
        print("EMPTY TEMPLATE: schema is valid; zero evidence records are present.")
        print("This is not evidence of research coverage and must not be reported as a completed search.")
        return 0

    seen: set[str] = set()
    errors: list[str] = [f"row {line}: {reason}" for line, reason in malformed_rows]
    warnings: list[str] = []
    for line, row in rows:
        source_id = (row.get("source_id") or "").strip()
        if not source_id:
            errors.append(f"row {line}: source_id is empty")
        elif source_id in seen:
            errors.append(f"row {line}: duplicate source_id {source_id}")
        seen.add(source_id)

        for field in (
            "source_type", "title", "canonical_url_or_file_ref", "discovery_platform",
            "access_date", "access_status", "decision",
        ):
            if not (row.get(field) or "").strip():
                errors.append(f"row {line}: {field} is empty")

        access_date = (row.get("access_date") or "").strip()
        if access_date:
            try:
                if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", access_date):
                    raise ValueError("noncanonical date")
                date.fromisoformat(access_date)
            except ValueError:
                errors.append(f"row {line}: access_date must use ISO format YYYY-MM-DD")

        status = (row.get("access_status") or "").strip()
        decision = (row.get("decision") or "").strip()
        if status and status not in ALLOWED:
            errors.append(f"row {line}: invalid access_status {status}")
        if decision and decision not in DECISIONS:
            errors.append(f"row {line}: invalid decision {decision}")

        evidence = (row.get("evidence_location_page_section") or "").strip()
        claim = (row.get("claim_supported") or "").strip()
        if status in FULL_REVIEW and not evidence:
            errors.append(f"row {line}: {status} requires an exact evidence location")
        if status in FULL_REVIEW and not claim:
            errors.append(f"row {line}: {status} requires a claim_supported value")
        if status in {"DISCOVERED", "METADATA_VERIFIED", "ABSTRACT_ONLY", "PREVIEW_ONLY", "NOT_AVAILABLE"} and not evidence:
            warnings.append(f"row {line}: no inspected evidence location; do not use for content/page-specific claims")
        if status == "EXCLUDED" and decision not in {"EXCLUDE", "NEEDS_CHECK"}:
            warnings.append(f"row {line}: EXCLUDED access status normally pairs with EXCLUDE or NEEDS_CHECK decision")

    for error in errors:
        print("ERROR:", error)
    for warning in warnings:
        print("WARN:", warning)
    if errors:
        return 1
    print(f"PASS: {len(rows)} populated source rows; schema, identifiers, dates, statuses, and review-evidence fields checked.")
    print("LIMITATION: this is an offline structure check; it does not prove source existence, access, or claim support.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
