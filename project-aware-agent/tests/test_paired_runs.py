import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from evaluate_paired_runs import summarize,CONDITIONS
class PairedTests(unittest.TestCase):
    def data(self):
        return {'tasks':['a','b'],'runs':[dict(task=t,condition=c,outcome='correct' if c=='agent_skill' else 'failed',tokens=10,review_locator='fixture',usage_locator='fixture') for t in ('a','b') for c in CONDITIONS]}
    def test_complete(self):
        r=summarize(self.data()); self.assertEqual(r['skill_with_agent']['improved'],2); self.assertEqual(r['conditions']['agent_skill']['tokens_per_correct'],10); self.assertIsNone(r['conditions']['model']['tokens_per_correct'])
    def test_missing(self):
        d=self.data(); d['runs'].pop(); self.assertEqual(summarize(d)['status'],'INCOMPLETE')
    def test_unknown_tokens(self):
        d=self.data(); d['runs'][-1]['tokens']=None; self.assertIsNone(summarize(d)['conditions']['agent_skill']['reported_tokens'])
    def test_duplicate(self):
        d=self.data(); d['runs'].append(d['runs'][0]); self.assertRaises(ValueError,summarize,d)
