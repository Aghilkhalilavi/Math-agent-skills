"""Offline agent-side logical adjudication using the bundled Math Logician.

Only the operator selects the trusted task and evidence paths. The provider
cannot call this entry point or replace the task. JSON and exit codes retain
the checker scope. No model is called, no arbitrary code is executed.
"""
from pathlib import Path
import json
import os
import subprocess
import sys

CHECKER = Path(__file__).resolve().parent.parent / "math-logician" / "scripts" / "judge.py"


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    checker = CHECKER.with_name("blueprint.py") if args[:1] == ["blueprint"] else CHECKER
    if checker != CHECKER:
        args = args[1:]
    if not checker.is_file():
        print(json.dumps({"status":"NOT_AVAILABLE","finding":"Bundled Math Logician checker missing; no logical verdict."}))
        return 2
    try:
        # Fixed, local project code only. Arguments are parsed by the checker;
        # use no shell, no model-generated commands, and a bounded timeout.
        proc = subprocess.run([sys.executable, "-B", "-X", "utf8", str(checker), *args],
                              capture_output=True, timeout=15, encoding="utf-8", check=False,
                              env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        if proc.returncode not in (0,1,2,3) or len(proc.stdout)>262144:
            raise ValueError("unexpected checker output")
        if "--help" in args or "-h" in args:
            print(proc.stdout, end="")
            return proc.returncode
        data=json.loads(proc.stdout)
        if not isinstance(data,dict):
            raise ValueError("invalid checker response")
        print(json.dumps(data, indent=2))
        return proc.returncode
    except (OSError,ValueError,subprocess.TimeoutExpired):
        print(json.dumps({"status":"NOT_AVAILABLE","finding":"Checker failed or timed out; no logical verdict."}))
        return 2


if __name__=="__main__":
    raise SystemExit(main())
