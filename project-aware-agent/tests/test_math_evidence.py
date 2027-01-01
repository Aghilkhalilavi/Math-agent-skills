#!/usr/bin/env python3
"""Regression tests for the structural math-evidence audit, not model accuracy."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_math_evidence.py"

def row(cid, status, deps=None, kind=None):
    item = {"id": cid, "statement": f"Test claim {cid}", "status": status}
    if deps is not None:
        item["depends_on"] = deps
    if kind:
        item["evidence"] = [{"kind": kind, "locator": "test fixture only"}]
    return item

class AuditTests(unittest.TestCase):
    def run_raw(self, raw, expected, file=False):
        if file:
            with tempfile.TemporaryDirectory() as d:
                p = Path(d) / "داده.json"
                p.write_bytes(raw)
                proc = subprocess.run([sys.executable, str(SCRIPT), "--input", str(p)], capture_output=True, timeout=10)
                self.assertEqual(p.read_bytes(), raw)
        else:
            proc = subprocess.run([sys.executable, str(SCRIPT)], input=raw, capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, expected, proc.stdout.decode("utf-8"))
        report = json.loads(proc.stdout)
        if expected != 1:
            self.assertEqual(report["input_sha256"], hashlib.sha256(raw).hexdigest())
            self.assertIn("Does not verify mathematical truth", report["scope"])
        return report
    def audit(self, claims, targets=(), expected=0, file=False):
        raw = json.dumps({"claims": claims, "targets": list(targets)}, ensure_ascii=False).encode("utf-8")
        return self.run_raw(raw, expected, file)
    def test_conditional_transitive(self):
        r=self.audit([row("t","proved",["l"],"proof"),row("l","proved",["h"],"proof"),row("h","assumption")],["t"], file=True)
        self.assertEqual(r["declared_claims"]["t"]["assumptions"],["h"])
        self.assertEqual(r["target_verdicts"]["t"],"declared_proved_conditional")
    def test_observation_cannot_prove(self):
        r=self.audit([row("o","observation",kind="calculation"),row("p","proved",["o"],"proof")],["p"],2)
        self.assertIn("unsupported_assertion",[i["kind"] for i in r["findings"]])
    def test_refutation_cannot_prove_affirmative(self):
        r=self.audit([row("f","refuted",kind="counterexample"),row("p","proved",["f"],"proof")],["f","p"],2)
        self.assertEqual(r["target_verdicts"]["f"],"declared_refuted")
        self.assertEqual(r["target_verdicts"]["p"],"unsupported_declared_proved")
    def test_missing_locator_type(self):
        r=self.audit([row("p","proved",kind="calculation")],["p"],2)
        self.assertEqual(r["findings"][0]["kind"],"missing_evidence_kind")
    def test_source_application_remains_declared_only(self):
        r=self.audit([row("s","verified_source",kind="source"),row("p","proved",["s"],"proof")],["p"])
        self.assertIn("hypothesis matching",r["scope"])
        self.assertEqual(r["target_verdicts"]["p"],"declared_proved")
    def test_cycle(self):
        r=self.audit([row("a","proved",["b"],"proof"),row("b","proved",["a"],"proof")],["a"],2)
        self.assertFalse(r["acyclic"])
        self.assertEqual(r["findings"][-1]["kind"],"dependency_cycle")
    def test_self_cycle(self):
        r=self.audit([row("a","proved",["a"],"proof")],["a"],2)
        self.assertFalse(r["acyclic"])
    def test_missing_dependence(self):
        self.audit([row("a","proved",["missing"],"proof")],expected=1)
    def test_duplicate_ids(self):
        self.audit([row("a","assumption"),row("a","assumption")],expected=1)
    def test_duplicate_json_keys(self):
        self.run_raw(b'{"claims":[],"claims":[]}',1)
    def test_nonfinite_json(self):
        self.run_raw(b'{"claims":NaN}',1)
    def test_assumption_cannot_hide_obligation(self):
        self.audit([row("x","blocked"),row("h","assumption",["x"])],expected=1)
    def test_unsettled_target(self):
        r=self.audit([row("x","conjecture")],["x"],2)
        self.assertEqual(r["findings"][-1]["kind"],"unresolved_target")
    def test_open_obligation_can_be_reported(self):
        self.assertEqual(self.audit([row("x","conjecture")])["status"],"STRUCTURE_OK")
    def test_bom(self):
        raw=b"\xef\xbb\xbf"+json.dumps({"claims":[row("x","assumption")]}).encode()
        self.assertEqual(self.run_raw(raw,0)["status"],"STRUCTURE_OK")
    def test_invalid_type(self):
        self.audit([{"id":"a","statement":"x","status":[] }],expected=1)
    def test_example_standalone(self):
        p=subprocess.run([sys.executable,str(SCRIPT),"--example"],capture_output=True,timeout=10)
        self.assertEqual(p.returncode,0)
        self.run_raw(p.stdout,0)

if __name__ == "__main__":
    unittest.main(verbosity=2)

class StrictEvidenceTests(unittest.TestCase):
    def test_fake_proof_cannot_pass_strict(self):
        d={'claims':[{'id':'P','statement':'2+2=5','status':'proved','evidence':[{'kind':'formal_checker','locator':'missing.fake'}]}],'targets':['P']}
        p=subprocess.run([sys.executable,str(SCRIPT),'--require-verified'],input=json.dumps(d).encode(),capture_output=True,timeout=10)
        self.assertEqual(p.returncode,3); r=json.loads(p.stdout); self.assertEqual(r['mathematical_validation'],'NOT_PERFORMED'); self.assertEqual(r['acceptance'],'REVIEW_REQUIRED')
