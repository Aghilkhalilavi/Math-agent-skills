#!/usr/bin/env python3
"""Conservative static width/alignment audit for LaTeX table column specs.

This is not a TeX parser. It checks the fixed-width column declarations used by
this project, accounts conservatively for inter-column padding, and verifies
that fixed-width text columns use the project's right-aligned Persian style.
"""
from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

LITERAL_ENVS = ("lstlisting", "verbatim", "Verbatim", "minted", "alltt", "verbatimtab")
PT_TO_CM = 2.54 / 72.27


def strip_literal_blocks(text: str) -> str:
    for env in LITERAL_ENVS:
        text = re.sub(
            rf"\\begin\{{{re.escape(env)}\*?\}}.*?\\end\{{{re.escape(env)}\*?\}}",
            "",
            text,
            flags=re.S,
        )
    return text


def strip_comments(text: str) -> str:
    cleaned = []
    for line in text.splitlines():
        cut = None
        for i, ch in enumerate(line):
            if ch != "%":
                continue
            n = 0
            j = i - 1
            while j >= 0 and line[j] == "\\":
                n += 1
                j -= 1
            if n % 2 == 0:
                cut = i
                break
        cleaned.append(line if cut is None else line[:cut])
    return "\n".join(cleaned)


def read_group(text: str, pos: int) -> tuple[str, int]:
    while pos < len(text) and text[pos].isspace():
        pos += 1
    if pos >= len(text) or text[pos] != "{":
        raise ValueError(f"expected '{{' at offset {pos}")
    start = pos + 1
    depth = 1
    pos += 1
    while pos < len(text):
        ch = text[pos]
        if ch == "\\":
            pos += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start:pos], pos + 1
        pos += 1
    raise ValueError("unclosed brace group")


def read_optional_bracket(text: str, pos: int) -> int:
    if pos >= len(text) or text[pos] != "[":
        return pos
    depth = 1
    pos += 1
    while pos < len(text):
        if text[pos] == "\\":
            pos += 2
            continue
        if text[pos] == "[":
            depth += 1
        elif text[pos] == "]":
            depth -= 1
            if depth == 0:
                return pos + 1
        pos += 1
    raise ValueError("unclosed optional column argument")


def parse_measure_cm(value: str) -> float:
    value = value.strip()
    m = re.fullmatch(r"([0-9]*\.?[0-9]+)\s*(cm|mm|pt|in)", value)
    if not m:
        raise ValueError(f"unsupported fixed column width: {value!r}")
    number = float(m.group(1))
    unit = m.group(2)
    return number if unit == "cm" else number / 10 if unit == "mm" else number * PT_TO_CM if unit == "pt" else number * 2.54


@dataclass
class SpecAudit:
    columns: int = 0
    fixed_width_cm: float = 0.0
    fixed_columns: int = 0
    non_right_fixed: list[str] | None = None
    unknown: list[str] | None = None

    def __post_init__(self):
        self.non_right_fixed = [] if self.non_right_fixed is None else self.non_right_fixed
        self.unknown = [] if self.unknown is None else self.unknown


def parse_spec(spec: str, custom_y: bool = True) -> SpecAudit:
    out = SpecAudit()
    i = 0
    prefix = ""
    while i < len(spec):
        if spec[i].isspace() or spec[i] in "|:":
            i += 1
            continue
        if spec.startswith(">{", i):
            group, i = read_group(spec, i + 1)
            prefix += group
            continue
        if spec.startswith("<{", i):
            _, i = read_group(spec, i + 1)
            continue
        if spec.startswith("@{", i) or spec.startswith("!{", i):
            _, i = read_group(spec, i + 1)
            continue
        ch = spec[i]
        if ch in "pmb":
            width, i = read_group(spec, i + 1)
            cm = parse_measure_cm(width)
            out.columns += 1
            out.fixed_columns += 1
            out.fixed_width_cm += cm
            if "\\raggedleft" not in prefix:
                out.non_right_fixed.append(f"{ch}{{{width}}}")
            prefix = ""
            continue
        if ch in "lcrX":
            out.columns += 1
            prefix = ""
            i += 1
            continue
        if ch == "Y" and custom_y:
            out.columns += 1
            prefix = ""
            i += 1
            continue
        if ch == "S":
            out.columns += 1
            prefix = ""
            i = read_optional_bracket(spec, i + 1)
            continue
        if ch == "*":
            count_text, i = read_group(spec, i + 1)
            nested, i = read_group(spec, i)
            count = int(count_text.strip())
            nested_audit = parse_spec(nested, custom_y)
            out.columns += count * nested_audit.columns
            out.fixed_columns += count * nested_audit.fixed_columns
            out.fixed_width_cm += count * nested_audit.fixed_width_cm
            out.non_right_fixed.extend(nested_audit.non_right_fixed * count)
            out.unknown.extend(nested_audit.unknown * count)
            prefix = ""
            continue
        # Common modifiers that do not create a column.
        if ch in "!@":
            i += 1
            continue
        out.unknown.append(ch)
        i += 1
        prefix = ""
    return out


def parse_table_width(expr: str, textwidth_cm: float) -> float:
    expr = expr.strip()
    if expr in (r"\textwidth", r"\linewidth"):
        return textwidth_cm
    m = re.fullmatch(r"([0-9]*\.?[0-9]+)\s*\\(?:textwidth|linewidth)", expr)
    if m:
        return float(m.group(1)) * textwidth_cm
    return parse_measure_cm(expr)


def extract_tables(source: str):
    pattern = re.compile(r"\\begin\{(tabularx|tabular|longtable)\}")
    for match in pattern.finditer(source):
        env = match.group(1)
        pos = match.end()
        try:
            if env == "tabularx":
                width_expr, pos = read_group(source, pos)
                spec, pos = read_group(source, pos)
            else:
                width_expr = r"\textwidth"
                spec, pos = read_group(source, pos)
            yield source.count("\n", 0, match.start()) + 1, env, width_expr, spec
        except ValueError as exc:
            yield source.count("\n", 0, match.start()) + 1, env, "ERROR", str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?", default="main.tex")
    parser.add_argument("--textwidth-cm", type=float, default=16.4)
    parser.add_argument("--padding-pt-per-column", type=float, default=6.0,
                        help="conservative total inter-column padding allowance per column")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    path = Path(args.source)
    if not path.is_file():
        print(f"ERROR: source not found: {path}", file=sys.stderr)
        return 2
    source = strip_comments(strip_literal_blocks(path.read_text(encoding="utf-8", errors="replace")))
    y_is_right_aligned = bool(re.search(
        r"\\newcolumntype\s*\{Y\}\s*\{>\{[^}]*\\raggedleft",
        source,
    ))

    rows = []
    failures = []
    for line, env, width_expr, spec in extract_tables(source):
        if width_expr == "ERROR":
            failures.append(f"line {line}: malformed {env} column specification: {spec}")
            continue
        try:
            audit = parse_spec(spec)
            target = parse_table_width(width_expr, args.textwidth_cm)
        except ValueError as exc:
            failures.append(f"line {line}: {exc}")
            continue
        padding_cm = audit.columns * args.padding_pt_per_column * PT_TO_CM
        estimated_fixed_cm = audit.fixed_width_cm + padding_cm
        status = "PASS"
        if audit.unknown:
            status = "REVIEW"
            failures.append(f"line {line}: unsupported column tokens: {', '.join(audit.unknown)}")
        if audit.non_right_fixed:
            status = "REVIEW"
            failures.append(f"line {line}: fixed-width columns without raggedleft: {', '.join(audit.non_right_fixed)}")
        if re.search(r"(?<![A-Za-z])Y(?![A-Za-z])", spec) and not y_is_right_aligned:
            status = "REVIEW"
            failures.append(f"line {line}: custom Y column is not defined as right-aligned")
        if estimated_fixed_cm > target + 1e-6:
            status = "FAIL"
            failures.append(
                f"line {line}: estimated fixed width {estimated_fixed_cm:.2f} cm exceeds {target:.2f} cm"
            )
        rows.append((line, env, audit.columns, audit.fixed_width_cm, estimated_fixed_cm, target, status))

    if not rows:
        failures.append("no active tabular/tabularx/longtable environments found")

    lines = [
        "# ممیزی عرض و تراز جدول‌ها — گزارش ممیزی",
        "",
        f"- فایل بررسی‌شده: `{path.name}`",
        f"- عرض متن مبنا: {args.textwidth_cm:.2f} cm (A4 با حاشیه‌های 23 mm)",
        f"- حاشیه محافظه‌کارانه ستون‌ها: {args.padding_pt_per_column:g} pt برای هر ستون",
        "- معیار تراز: ستون‌های ثابت فارسی باید با `\\raggedleft` تعریف شده باشند؛ ستون‌های عددی/انعطاف‌پذیر تابع تعریف اختصاصی خود هستند.",
        "",
        "| ردیف | خط سورس | محیط | تعداد ستون | عرض ثابت | برآورد با فاصله‌ها | حد مجاز | تراز | وضعیت |",
        "|---:|---:|---|---:|---:|---:|---:|---|---|",
    ]
    for index, row in enumerate(rows, 1):
        line, env, cols, fixed, estimated, target, status = row
        alignment = "راست‌چین" if status == "PASS" else "نیازمند بررسی"
        lines.append(
            f"| {index} | {line} | `{env}` | {cols} | {fixed:.2f} cm | {estimated:.2f} cm | {target:.2f} cm | {alignment} | {status} |"
        )
    lines.extend(["", f"**نتیجه: {'PASS' if not failures else 'REVIEW/FAIL'}** — {len(rows)} جدول فعال بررسی شد."])
    if failures:
        lines.extend(["", "## موارد نیازمند رسیدگی", *[f"- {item}" for item in failures]])
    report = "\n".join(lines) + "\n"
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(report, encoding="utf-8")
    print(report)
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
