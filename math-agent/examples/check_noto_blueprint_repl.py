"""Check the bundled three-lemma proof through Lean REPL's JSON protocol."""

import argparse
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repl", type=Path, required=True, help="path to the built Lean REPL executable")
    args = parser.parse_args()
    proof = Path(__file__).resolve().with_name("NotoBlueprint.lean")
    request = json.dumps({"cmd": proof.read_text(encoding="utf-8")})
    try:
        proc = subprocess.run(
            [str(args.repl.resolve())], input=request + "\n\n", capture_output=True,
            encoding="utf-8", timeout=30, check=True,
        )
    except (OSError, subprocess.SubprocessError, UnicodeError) as exc:
        parser.exit(1, f"Lean REPL could not complete: {exc}\n")
    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError:
        parser.exit(1, "Lean REPL returned invalid JSON.\n")
    if not isinstance(result, dict):
        parser.exit(1, "Lean REPL returned an invalid response object.\n")
    messages = result.get("messages", [])
    if not isinstance(messages, list) or any(
        not isinstance(item, dict)
        or item.get("severity") not in ("info", "warning", "error")
        or not isinstance(item.get("data"), str)
        for item in messages
    ):
        parser.exit(1, "Lean REPL returned invalid diagnostics.\n")
    problems = [item["data"] for item in messages if item["severity"] != "info"]
    env = result.get("env")
    if problems or "message" in result or type(env) is not int or env < 0:
        parser.exit(1, f"Lean REPL did not verify the proof: {problems or result}\n")

    declarations = ["L1", "L2", "L3", "blueprint"]
    diagnostics = {item["data"].strip() for item in messages if item["severity"] == "info"}
    for name in declarations:
        expected = f"'NotoBlueprint.{name}' does not depend on any axioms"
        if expected not in diagnostics:
            parser.exit(1, f"Missing axiom report for NotoBlueprint.{name}\n")
    print(json.dumps({"status": "LEAN_REPL_CHECKED", "axiom_free": declarations}))


if __name__ == "__main__":
    main()
