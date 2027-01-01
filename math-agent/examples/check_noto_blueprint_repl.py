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
    proc = subprocess.run(
        [str(args.repl.resolve())], input=request + "\n\n", capture_output=True,
        encoding="utf-8", timeout=30, check=True,
    )
    result = json.loads(proc.stdout)
    messages = result.get("messages", [])
    errors = [item["data"] for item in messages if item["severity"] == "error"]
    if errors or result.get("message") or type(result.get("env")) is not int:
        parser.exit(1, f"Lean REPL rejected the proof: {errors or result}\n")

    declarations = ["L1", "L2", "L3", "blueprint"]
    diagnostics = {item["data"].strip() for item in messages if item["severity"] == "info"}
    for name in declarations:
        expected = f"'NotoBlueprint.{name}' does not depend on any axioms"
        if expected not in diagnostics:
            parser.exit(1, f"Missing axiom report for NotoBlueprint.{name}\n")
    print(json.dumps({"status": "LEAN_REPL_CHECKED", "axiom_free": declarations}))


if __name__ == "__main__":
    main()
