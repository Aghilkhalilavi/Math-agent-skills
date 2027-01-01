import copy
import json
from pathlib import Path
import unittest
from lesson_review import review
from math_agent import InputError
EXAMPLE=Path(__file__).resolve().parents[1]/'examples/14-lesson-review.json'
class LessonReviewTests(unittest.TestCase):
    def setUp(self):self.data=json.loads(EXAMPLE.read_text())
    def test_success_and_scope(self):
        r=review(self.data);self.assertEqual((r['status'],r['passed'],r['total']),('READY_FOR_HUMAN_REVIEW',3,3));self.assertFalse(r['automatic_promotion']);self.assertFalse(r['rule_applied_to_model']);self.assertFalse(r['model_training'])
    def test_duplicate_train_fresh(self):
        self.data['fresh_cases'][0]['job']=self.data['training_jobs'][0]
        with self.assertRaises(InputError):review(self.data)
    def test_duplicate_across_fresh_regression(self):
        self.data['regression_cases'][0]['job']=dict(reversed(list(self.data['fresh_cases'][0]['job'].items())))
        with self.assertRaises(InputError):review(self.data)
    def test_duplicate_id(self):
        self.data['regression_cases'][0]['id']=self.data['fresh_cases'][0]['id']
        with self.assertRaises(InputError):review(self.data)
    def test_wrong_expected(self):
        self.data['fresh_cases'][0]['expected_status']='VERIFIED';r=review(self.data);self.assertEqual((r['status'],r['passed']),('REVISE',2))
    def test_bad_answer(self):
        self.data['fresh_cases'][0]['expected_answer']['value']=0;r=review(self.data);self.assertEqual(r['status'],'REVISE')
    def test_bad_certificate(self):
        self.data['fresh_cases'][0]['expected_certificate']='NOT_PERFORMED';self.assertEqual(review(self.data)['status'],'REVISE')
    def test_invalid_operation(self):
        self.data['fresh_cases'][0]['job']['point']=[True,0];r=review(self.data);self.assertEqual(r['status'],'REVISE');self.assertEqual(r['cases'][0]['observed']['status'],'ERROR')
    def test_missing_regression(self):
        self.data['regression_cases']=[]
        with self.assertRaises(InputError):review(self.data)
    def test_unknown_status(self):
        self.data['fresh_cases'][0]['expected_status']='PROVED'
        with self.assertRaises(InputError):review(self.data)
