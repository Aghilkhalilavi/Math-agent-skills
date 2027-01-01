import json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from pilot_plan import prepare, CONDITIONS, DEV

DEV_TASKS=json.loads(DEV.read_text())
# Synthetic descriptions exercise the planner only; they are not a validated held-out panel.
def fixture():
    return [{"id":f"P{i}","question":f"synthetic prompt {i}","domain":"test","category":c,
             "grading":"exact" if i<2 else "human"}
            for i,c in enumerate(("calculation","multistep","proof","refutation"))]
def plan(t=None,seed=300,h="a"*64):
    return prepare(json.dumps(fixture() if t is None else t).encode(),DEV_TASKS,h,seed)

class PilotPlanTests(unittest.TestCase):
    def test_complete_pairs_no_execution(self):
        p=plan()
        self.assertEqual(p["status"],"PLANNED_NOT_RUN")
        self.assertEqual((len(p["tasks"]),p["repeats"],p["cells"]),(4,2,32))
        self.assertEqual(p["results"],None)
        self.assertEqual(p["live_provider_calls"],0)
        self.assertEqual({(x["task"],x["repeat"],x["condition"]) for x in p["order"]},
                         {(t["id"],i,c) for t in fixture() for i in (1,2) for c in CONDITIONS})
    def test_seed(self):
        self.assertEqual(plan(),plan())
        self.assertNotEqual(plan()["order"],plan(seed=301)["order"])
    def test_no_answer_leak(self):
        t=fixture();t[0]["expected"]="42"
        with self.assertRaises(ValueError):plan(t)
    def test_reject_development_overlap(self):
        t=fixture();t[0]["question"]="  "+DEV_TASKS[0]["question"].upper()+" "
        with self.assertRaisesRegex(ValueError,"overlap"):plan(t)
        t=fixture();t[0]["id"]=DEV_TASKS[0]["id"]
        with self.assertRaises(ValueError):plan(t)
    def test_reject_duplicate_and_missing_category(self):
        t=fixture();t[1]["id"]=t[0]["id"]
        with self.assertRaises(ValueError):plan(t)
        t=fixture();t[1]["category"]=t[0]["category"]
        with self.assertRaises(ValueError):plan(t)
    def test_bad_digest_and_duplicate_json_key(self):
        with self.assertRaises(ValueError):plan(h="bad")
        with self.assertRaisesRegex(ValueError,"duplicate JSON key"):
            prepare(b'[{"id":"a","id":"b"}]',DEV_TASKS,"a"*64)
