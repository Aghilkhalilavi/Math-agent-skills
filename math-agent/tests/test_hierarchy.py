"""Operator authority, proof release and logic routing regressions."""
import json
import unittest
from unittest.mock import patch
from agent_runtime import run, dispatch, Budget, sha
from proof_review import parse_review
from skill_router import select
from test_runtime import fixture, response, JOB, PROVIDERS
from test_upgrade320 import reply, CLEAR, ISSUE

class Hierarchy(unittest.TestCase):
    def test_repair_keeps_required_binding_format(self):
        expected = dispatch({'job_json': json.dumps(JOB)})['answer']
        revised = json.dumps({'tool_call_id': '1:c', 'answer': expected})
        provider, requests = fixture(
            'openai', response('openai'), reply('openai', 'Invalid draft'),
            reply('openai', json.dumps(ISSUE)), reply('openai', revised),
            reply('openai', json.dumps(CLEAR)),
        )
        result = run(provider, 'change basis', trusted_job=JOB,
                     require_proof_review=True, budget=Budget(max_calls=5))
        self.assertIn('return exactly JSON with tool_call_id', requests[3]['instructions'])
        self.assertEqual(result['review_gate'], 'PASSED_ADVISORY')
        self.assertEqual(result['final_evidence']['task_binding'], 'OPERATOR_TYPED_JOB_MATCH')
        self.assertEqual(result['answer'], revised)

    @patch('providers.http_post', side_effect=AssertionError('live calls are disabled in this test'))
    def test_certified_agent_release_across_offline_providers(self, live_transport):
        expected = dispatch({'job_json': json.dumps(JOB)})['answer']
        for name in PROVIDERS:
            for altered in (False, True):
                with self.subTest(provider=name, altered=altered):
                    answer = {'incorrect': True} if altered else expected
                    binding_id = '1:ollama-0' if name == 'ollama' else '1:c'
                    provider, requests = fixture(
                        name, response(name),
                        reply(name, json.dumps({'tool_call_id': binding_id, 'answer': answer})),
                    )
                    result = run(provider, 'مختصات بردار را نسبت به پایهٔ جدید حساب کن',
                                 trusted_job=JOB)
                    self.assertEqual(result['execution_kind'], 'FIXTURE_TRANSPORT')
                    self.assertTrue(result['skill_loaded'])
                    self.assertIn('linear', result['selected_domains'])
                    self.assertEqual(len(requests), 2)
                    self.assertEqual(result['tools'][0]['result']['independent_certificate']['status'],
                                     'CERTIFICATE_VALID')
                    if altered:
                        self.assertEqual(result['status'], 'STOPPED')
                        self.assertIsNone(result['answer'])
                        self.assertEqual(result['final_evidence']['status'], 'TYPED_ANSWER_CONFLICT')
                    else:
                        self.assertEqual(result['status'], 'ANSWER_UNVERIFIED')
                        self.assertEqual(result['final_evidence']['task_binding'],
                                         'OPERATOR_TYPED_JOB_MATCH')
        live_transport.assert_not_called()

    def test_frozen_job_rejects_wrong_input_before_dispatch(self):
        wrong={**JOB,'vector':[0,0]}
        for condition in ('agent','agent_skill'):
            p,_=fixture('openai',response('openai',args={'job_json':json.dumps(wrong)}),
                        reply('openai',json.dumps({'tool_call_id':'1:c','answer':dispatch({'job_json':json.dumps(wrong)})['answer']})))
            with patch('agent_runtime.dispatch', side_effect=AssertionError('must not dispatch')):
                r=run(p,'change basis of [3,2]',condition, trusted_job=JOB)
            self.assertIsNone(r['answer'])
            self.assertEqual(r['status'],'STOPPED')
            self.assertIn('operator-frozen',r['tools'][0]['result']['error'])
            self.assertEqual(r['final_evidence']['task_binding'],'NO_MATCH')
    def test_correct_frozen_job_is_scoped(self):
        p,_=fixture('openai',response('openai'),reply('openai',json.dumps({'tool_call_id':'1:c','answer':dispatch({'job_json':json.dumps(JOB)})['answer']})))
        r=run(p,'change basis',trusted_job=JOB)
        self.assertEqual(r['status'],'ANSWER_UNVERIFIED')
        self.assertEqual(r['trusted_job_sha256'],sha(JOB))
        self.assertEqual(r['final_evidence']['task_binding'],'OPERATOR_TYPED_JOB_MATCH')
    def test_operator_lock_requires_agent(self):
        for condition in ('model','model_skill'):
            p,_=fixture('openai')
            with self.assertRaises(ValueError):run(p,'basis',condition,trusted_job=JOB)
            with self.assertRaises(ValueError):run(p,'proof',condition,require_proof_review=True)
    def test_known_material_gaps_stop(self):
        for calls in (2,3,4):
            p,_=fixture('openai',reply('openai','draft'),reply('openai',json.dumps(ISSUE)),
                        reply('openai','revision'),reply('openai',json.dumps(ISSUE)))
            r=run(p,'proof',proof_review=True,budget=Budget(max_calls=calls))
            self.assertEqual(r['status'],'STOPPED')
            self.assertIsNone(r['answer'])
            self.assertTrue(r['blocked_candidate'])
            self.assertEqual(r['review_gate'],'BLOCKED_MATERIAL_FINDING')
    def test_strict_review_unknown_stops(self):
        for wire in (reply('openai','bad JSON'),reply('openai',json.dumps({'verdict':'UNCERTAIN','findings':[{'location':'step','issue':'not justified','impact':'UNCERTAIN'}]}))):
            p,_=fixture('openai',reply('openai','draft'),wire)
            r=run(p,'proof',require_proof_review=True)
            self.assertEqual(r['review_gate'],'BLOCKED_REVIEW_INCOMPLETE')
            self.assertIsNone(r['answer'])
    def test_repaired_and_reaudited_remains_unverified(self):
        p,_=fixture('openai',reply('openai','draft'),reply('openai',json.dumps(ISSUE)),reply('openai','revision'),reply('openai',json.dumps(CLEAR)))
        r=run(p,'proof',require_proof_review=True)
        self.assertEqual(r['review_gate'],'PASSED_ADVISORY')
        self.assertEqual(r['status'],'ANSWER_UNVERIFIED')
        self.assertEqual(r['answer'],'revision')
    def test_contradictory_review_schema(self):
        with self.assertRaises(ValueError):parse_review(json.dumps({'verdict':'UNCERTAIN','findings':ISSUE['findings']}))
    def test_logic_router(self):
        for prompt in ('داور منطق ریاضی','منطق مرتبه اول و سورها','first-order logic','∀x ∃y R(x,y)','propositional logic'):
            with self.subTest(prompt=prompt):
                sel=select(prompt)
                self.assertIn('proof',sel.domains)
                self.assertIn('proof-audit',sel.supplements)

if __name__=='__main__':unittest.main()
