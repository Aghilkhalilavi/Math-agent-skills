import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT=Path(__file__).resolve().parent.parent
LOGIC=ROOT.parent/'math-logician'/'references'

class LogicIntegration(unittest.TestCase):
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
