import importlib.util
import unittest
from pathlib import Path
P=Path(__file__).resolve().parents[1]/"scripts/audit_research_run.py"
spec=importlib.util.spec_from_file_location("research_run",P)
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def attempt(id,route="induction",outcome="FAILED",usage=None,state="a"*64,evidence=None,**kw):
    return dict(id=id,route=route,outcome=outcome,input_state_sha256=state,
                usage=usage or dict(status="MEASURED",input_tokens=3,output_tokens=2,locator="synthetic test datum"),
                evidence=evidence or [],**kw)

def run(*rows,max_tokens=20,max_attempts=10):
    return m.audit(dict(problem_id="synthetic",statement="test fixture, not a proof",
                        budget=dict(max_attempts=max_attempts,max_total_tokens=max_tokens),attempts=list(rows)))

class TestResearchRun(unittest.TestCase):
    def test_count_failures(self):
        r=run(attempt("a"),attempt("b",route="case analysis"))
        self.assertEqual(r["reported_tokens_lower_bound"],10)
        self.assertEqual(r["outcomes"]["FAILED"],2)
        self.assertEqual(r["remaining_tokens"],10)
    def test_at_limit_stops(self):
        self.assertEqual(run(attempt("a"),max_tokens=5)["recommended_action"],"STOP_BUDGET")
    def test_exceeded(self):
        self.assertEqual(run(attempt("a"),max_tokens=4)["budget_status"],"EXCEEDED")
    def test_attempt_budget(self):
        self.assertEqual(run(attempt("a"),max_attempts=1)["recommended_action"],"STOP_BUDGET")
    def test_unknown_not_zero(self):
        r=run(attempt("a",usage=dict(status="UNKNOWN",input_tokens=None,output_tokens=None)))
        self.assertIsNone(r["remaining_tokens"])
        self.assertEqual(r["recommended_action"],"STOP_UNKNOWN_USAGE")
    def test_unknown_at_attempt_limit(self):
        r=run(attempt("a",usage=dict(status="UNKNOWN",input_tokens=None,output_tokens=None)),max_attempts=1)
        self.assertEqual(r["recommended_action"],"STOP_BUDGET")
    def test_false_measured(self):
        with self.assertRaises(ValueError):
            run(attempt("a",usage=dict(status="MEASURED",input_tokens=True,output_tokens=2,locator="x")))
    def test_missing_locator(self):
        with self.assertRaises(ValueError):
            run(attempt("a",usage=dict(status="MEASURED",input_tokens=2,output_tokens=2)))
    def test_duplicate_route(self):
        r=run(attempt("a"),attempt("b",route=" INDUCTION "))
        self.assertEqual(r["recommended_action"],"REVIEW_DUPLICATE_ROUTE")
        self.assertEqual(len(r["potential_duplicate_attempts"]),1)
    def test_changed_state_not_duplicate(self):
        self.assertEqual(run(attempt("a"),attempt("b",state="b"*64))["potential_duplicate_attempts"],[])
    def test_reasoned_repeat(self):
        self.assertEqual(run(attempt("a"),attempt("b",repetition_reason="planned repeat"))["potential_duplicate_attempts"],[])
    def test_claim_never_verified(self):
        r=run(attempt("a",outcome="CLAIMED_PROOF",evidence=[dict(kind="formal_checker_report",locator="synthetic fixture")]))
        self.assertEqual(r["proof_validation"],"NOT_PERFORMED")
        self.assertEqual(r["recommended_action"],"REVIEW_PROOF_CLAIM")
    def test_wrong_kind_for_refutation(self):
        r=run(attempt("a",outcome="CLAIMED_REFUTATION",evidence=[dict(kind="proof_draft",locator="example")]))
        self.assertEqual(r["claims_missing_declared_evidence"],["a"])
    def test_local_no_llm(self):
        r=run(attempt("a",usage=dict(status="LOCAL_NO_LLM",input_tokens=None,output_tokens=None)))
        self.assertEqual(r["local_no_llm_attempts"],1)
        self.assertEqual(r["reported_tokens_lower_bound"],0)
    def test_duplicate_ids(self):
        with self.assertRaises(ValueError): run(attempt("a"),attempt("a"))
    def test_unknown_usage_with_counts_rejected(self):
        with self.assertRaises(ValueError):
            run(attempt("a",usage=dict(status="UNKNOWN",input_tokens=0,output_tokens=0)))

class StrictUsageTests(unittest.TestCase):
    def test_unverified_usage_cannot_pass_strict(self):
        import json, subprocess, sys, tempfile
        from pathlib import Path
        path=Path(__file__).resolve().parents[1]/'scripts'/'audit_research_run.py'
        data={'problem_id':'test','statement':'x','budget':{'max_attempts':3,'max_total_tokens':100},'attempts':[{'id':'1','route':'draft','input_state_sha256':'0'*64,'outcome':'DRAFT','usage':{'status':'MEASURED','input_tokens':0,'output_tokens':0,'locator':'fake'},'evidence':[]}]}
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'case.json'; f.write_text(json.dumps(data)); p=subprocess.run([sys.executable,str(path),str(f),'--require-authenticated'],capture_output=True,timeout=10)
        self.assertEqual(p.returncode,3); self.assertEqual(json.loads(p.stdout)['usage_authentication'],'NOT_PERFORMED')
