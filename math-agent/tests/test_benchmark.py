import json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from benchmark import plan,load_tasks,prompt,exact_grade,execute,grade
from providers import Provider
class BenchmarkTests(unittest.TestCase):
    def test_plan(self):
        p=plan();self.assertEqual((p['tasks'],p['cells'],p['exact_tasks'],p['human_rubric_tasks']),(32,128,24,8));self.assertEqual(len(set(p['order'])),128)
        self.assertEqual(p,plan());self.assertNotEqual(p['order'],plan(301)['order'])
        for t in load_tasks():self.assertNotIn('expected',t);self.assertIn(t['question'],prompt(t))
    def test_exact(self):
        self.assertTrue(exact_grade('{"answer":"2/4"}','1/2'));self.assertFalse(exact_grade('{"answer":"0.5"}','1/2'));self.assertFalse(exact_grade('{"answer":"no","answer":"yes"}','yes'))
    def test_fixture_refused(self):
        p=Provider('openai','fixture',transport=lambda *a:{'status':'completed','output':[{'type':'message','content':[{'type':'output_text','text':'{"answer":"1"}'}]}],'usage':{'input_tokens':10,'output_tokens':5,'total_tokens':15}})
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'run.jsonl';r=execute(p,f,global_calls=1);self.assertEqual(r['completed_cells'],1)
            self.assertEqual(r['status'],'GLOBAL_BUDGET')
            with self.assertRaisesRegex(ValueError,'fixture'):grade(f)
