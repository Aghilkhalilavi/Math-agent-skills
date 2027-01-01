import copy
import json
import unittest
from pathlib import Path
from unittest.mock import patch
import blueprint as b
import judge

ROOT=Path(__file__).resolve().parents[1]/"references"

class BlueprintTests(unittest.TestCase):
    def setUp(self):
        self.bp=json.loads((ROOT/'blueprint-example.json').read_text())
        self.certs=json.loads((ROOT/'blueprint-certificates.json').read_text())
        self.pin=b.digest(self.bp)
    def check(self,certs=None):
        return b.check(self.bp,self.certs if certs is None else certs,self.pin)
    def test_complete(self):
        r=self.check()
        self.assertEqual(r['status'],'BLUEPRINT_RULE_CHECKED')
        self.assertEqual(r['checked_claims'],3)
        self.assertTrue(all(n['status']=='RULE_CHECKED' for n in r['nodes']))
    def test_plan_not_proof(self):
        p=b.plan(self.bp)
        self.assertEqual(p['status'],'PLAN_ONLY')
        self.assertEqual(p['blueprint_sha256'],self.pin)
        self.assertEqual(len(p['nodes']),3)
    def test_missing_ancestor_blocks_descendants(self):
        c=dict(self.certs);del c['L1']
        r=self.check(c)
        self.assertEqual([n['status'] for n in r['nodes']],['MISSING_CERTIFICATE','BLOCKED_DEPENDENCY','BLOCKED_DEPENDENCY'])
        self.assertEqual(r['checked_claims'],0)
    def test_bad_certificate_blocks_descendants(self):
        c=copy.deepcopy(self.certs);c['L1']['task_sha256']='0'*64
        with patch('blueprint.judge.assess',wraps=judge.assess) as m:
            r=self.check(c)
            self.assertEqual(m.call_count,1)
        self.assertEqual(r['nodes'][0]['status'],'PROOF_REJECTED')
        self.assertEqual(r['status'],'BLUEPRINT_INCOMPLETE')
    def test_modified_plan_rejected_even_with_fresh_pin_from_solver(self):
        changed=copy.deepcopy(self.bp);changed['premises'].append(['false'])
        with self.assertRaises(judge.Rejected):b.check(changed,self.certs,self.pin)
    def test_unknown_certificate_and_null(self):
        with self.assertRaises(judge.Rejected):self.check({**self.certs,'unplanned':{}})
        c={**self.certs,'L1':None}
        self.assertEqual(self.check(c)['nodes'][0]['status'],'PROOF_REJECTED')
    def test_bad_graph(self):
        for deps in (['L3'],['unknown'],['L1','L1'],['L1']):
            p=copy.deepcopy(self.bp);p['claims'][0]['depends_on']=deps
            with self.subTest(deps=deps),self.assertRaises(judge.Rejected):b.plan(p)
    def test_signature_and_open_formula(self):
        for goal in (['pred','P',['var','x']],['pred','P']):
            p=copy.deepcopy(self.bp);p['claims'][0]['goal']=goal
            with self.assertRaises(judge.Rejected):b.plan(p)
    def test_unrelated_claim(self):
        p=copy.deepcopy(self.bp);p['claims'].append({'id':'extra','goal':['pred','X'],'depends_on':[]})
        with self.assertRaises(judge.Rejected):b.plan(p)
    def test_invalid_or_missing_operator_pin(self):
        for pin in (None,'','F'*64):
            with self.assertRaises(judge.Rejected):b.check(self.bp,self.certs,pin)
    def test_wrong_proof_for_right_task(self):
        c=copy.deepcopy(self.certs)
        c['L1']['proof']={'rule':'premise','formula':self.bp['claims'][0]['goal'],'children':[]}
        self.assertEqual(self.check(c)['nodes'][0]['status'],'PROOF_REJECTED')
    def test_independent_branch_still_checked(self):
        bp=copy.deepcopy(self.bp)
        q=bp['claims'][0]['goal']; p=bp['premises'][2]
        bp['claims'][1].update(goal=p,depends_on=[])
        bp['claims'][2]['goal']=['and',q,p]
        plan=b.plan(bp)
        hashes={n['id']:n['task_sha256'] for n in plan['nodes']}
        certs={'L2':{'task_sha256':hashes['L2'],'proof':{'rule':'premise','formula':p,'children':[]}}}
        out=b.check(bp,certs,plan['blueprint_sha256'])
        statuses={n['id']:n['status'] for n in out['nodes']}
        self.assertEqual(statuses,{'L1':'MISSING_CERTIFICATE','L2':'RULE_CHECKED','L3':'BLOCKED_DEPENDENCY'})
    def test_unordered_claims(self):
        p=copy.deepcopy(self.bp);p['claims'].reverse()
        self.assertEqual(b.check(p,self.certs,b.digest(p))['status'],'BLUEPRINT_RULE_CHECKED')

if __name__=='__main__':unittest.main()
