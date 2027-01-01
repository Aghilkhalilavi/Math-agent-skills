"""Regression for packaged routing and referenced local modules, not an LLM benchmark."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]

class ApplicationWorkflowTests(unittest.TestCase):
    def test_on_demand_reference_and_all_routes_present(self):
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/math-application-workflows.md", skill)
        ref = (ROOT / "references/math-application-workflows.md").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r"^\| (Learn a concept|Design a course/test|Grade a proof|Discover or model|Compute|Survey/write|Reproduce research|Design mathematical visuals or LaTeX|Reuse experience) \|", ref, re.M), ["Learn a concept", "Design a course/test", "Grade a proof", "Discover or model", "Compute", "Survey/write", "Reproduce research", "Design mathematical visuals or LaTeX", "Reuse experience"])
        for link in re.findall(r"\b([a-z-]+\.md)\b", ref):
            if link == "SKILL.md":
                continue
            self.assertTrue((ROOT / "references" / link).is_file(), link)

    def test_canonical_evidence_and_scope_guards_exist(self):
        ref = (ROOT / "references/math-application-workflows.md").read_text(encoding="utf-8")
        for marker in ("held-out", "unmeasured", "actual target", "denominator", "not automatically", "execution contract"):
            self.assertIn(marker, ref)

if __name__ == "__main__":
    unittest.main()
