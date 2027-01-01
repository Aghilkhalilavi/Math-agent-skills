import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

from examples import check_noto_blueprint_repl

ROOT=Path(__file__).resolve().parent.parent
LOGIC=ROOT.parent/'math-logician'/'references'

class LogicIntegration(unittest.TestCase):
    def test_repl_rejects_warning_or_malformed_response(self):
        diagnostics = [
            {"severity": "info", "data": f"'NotoBlueprint.{name}' does not depend on any axioms"}
            for name in ("L1", "L2", "L3", "blueprint")
        ]
        for output in (
            "not JSON",
            json.dumps({"env": 0, "messages": [None]}),
            json.dumps({"env": 0, "messages": [
                *diagnostics, {"severity": "warning", "data": "unexpected warning"},
            ]}),
        ):
            with self.subTest(output=output), patch.object(sys, "argv", ["check", "--repl", "repl"]):
                with patch.object(check_noto_blueprint_repl.subprocess, "run",
                                  return_value=subprocess.CompletedProcess([], 0, stdout=output)):
                    with patch("sys.stderr"), self.assertRaises(SystemExit) as exc:
                        check_noto_blueprint_repl.main()
                    self.assertEqual(exc.exception.code, 1)

    def run_logic(self,*args):
        p=subprocess.run([sys.executable,'-B',str(ROOT/'agent_runtime.py'),'logic',*map(str,args)],
                         capture_output=True,text=True,timeout=20)
        return p.returncode,json.loads(p.stdout)

    def test_operator_witness(self):
        code,r=self.run_logic('--task',LOGIC/'quantifier-task.json','--countermodel',LOGIC/'quantifier-model.json')
        self.assertEqual(code,2)
        self.assertEqual(r['semantic']['status'],'COUNTERMODEL')
        self.assertEqual(r['finite_model']['premise_values'],[True])

    def test_search(self):
        code,r=self.run_logic('--task',LOGIC/'quantifier-task.json','--search-domain',2)
        self.assertEqual(code,2)
        self.assertEqual(r['finite_model']['status'],'COUNTERMODEL')

    def test_certificate_path(self):
        code,r=self.run_logic('--task',LOGIC/'example.json','--certificate',LOGIC/'example-proof.json')
        self.assertEqual(code,0)
        self.assertEqual(r['proof_status'],'RULE_CHECKED')

    def test_missing_task_not_verified(self):
        code,r=self.run_logic('--task',LOGIC/'missing.json')
        self.assertEqual(code,1)
        self.assertEqual(r['status'],'INVALID_INPUT')

    def test_missing_required_argument_is_invalid_input(self):
        for args, missing in (
            ((), '--task'),
            (('blueprint', 'check', '--blueprint', LOGIC/'blueprint-example.json',
              '--certificates', LOGIC/'blueprint-certificates.json'), '--expected-blueprint-sha256'),
        ):
            with self.subTest(missing=missing):
                code, result = self.run_logic(*args)
                self.assertEqual(code, 1)
                self.assertEqual(result['status'], 'INVALID_INPUT')
                self.assertIn(missing, result['finding'])

    def test_persian_path_error_survives_ascii_stdout(self):
        task = LOGIC / 'پرونده-ناموجود.json'
        proc = subprocess.run(
            [sys.executable, '-B', str(ROOT/'agent_runtime.py'), 'logic', '--task', str(task)],
            env={**os.environ, 'PYTHONIOENCODING': 'ascii'},
            capture_output=True, encoding='ascii', timeout=20,
        )
        self.assertEqual(proc.returncode, 1)
        result = json.loads(proc.stdout)
        self.assertEqual(result['status'], 'INVALID_INPUT')
        self.assertIn(task.name, result['finding'])

    def test_blueprint_operator_path(self):
        code,plan=self.run_logic('blueprint','plan','--blueprint',LOGIC/'blueprint-example.json')
        self.assertEqual(code,0)
        self.assertEqual(plan['status'],'PLAN_ONLY')
        code,r=self.run_logic('blueprint','check','--blueprint',LOGIC/'blueprint-example.json',
                              '--certificates',LOGIC/'blueprint-certificates.json',
                              '--expected-blueprint-sha256',plan['blueprint_sha256'])
        self.assertEqual(code,0)
        self.assertEqual(r['status'],'BLUEPRINT_RULE_CHECKED')
        self.assertEqual(r['checked_claims'],3)

    def test_blueprint_rejects_unpinned_task(self):
        code,r=self.run_logic('blueprint','check','--blueprint',LOGIC/'blueprint-example.json',
                              '--certificates',LOGIC/'blueprint-certificates.json',
                              '--expected-blueprint-sha256','0'*64)
        self.assertEqual(code,1)
        self.assertEqual(r['status'],'INVALID_INPUT')

if __name__=='__main__':unittest.main()
