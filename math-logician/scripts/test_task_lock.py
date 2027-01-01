"""Test externally pinned task, even against a fresh valid proof of another task."""
import unittest
import judge as j

class TaskLock(unittest.TestCase):
    def setUp(self):
        self.task={'premises':[['pred','P']],'goal':['pred','P']}
        self.other={'premises':[['pred','Q']],'goal':['pred','Q']}
    def test_digest_mismatch_even_with_fresh_certificate(self):
        digest=j.assess(self.task)['task_sha256']
        other_digest=j.assess(self.other)['task_sha256']
        cert={'task_sha256':other_digest,'proof':{'rule':'premise','formula':['pred','Q'],'children':[]}}
        self.assertEqual(j.assess(self.other,cert)['proof_status'],'RULE_CHECKED')
        with self.assertRaises(j.Rejected):j.assess(self.other,cert,expected_task_sha256=digest)
    def test_digest_match_and_invalid_digest(self):
        digest=j.assess(self.task)['task_sha256']
        self.assertEqual(j.assess(self.task,expected_task_sha256=digest)['operator_task_lock'],'MATCH')
        for invalid in ('x','G'*64,123):
            with self.assertRaises(j.Rejected):j.assess(self.task,expected_task_sha256=invalid)
