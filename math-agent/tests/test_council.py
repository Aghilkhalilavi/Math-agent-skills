"""Local and fixture-only council regressions; no paid or live calls."""
import json
import unittest
from unittest.mock import patch
from agent_runtime import run, Budget, sha
from council import plan, ROLE_IDS
from providers import Provider, ProviderError
from test_runtime import fixture, response
from test_upgrade320 import reply, CLEAR, ISSUE

PROOF="Prove that x/x=1 for every real x, or refute."

class CouncilTests(unittest.TestCase):
    def test_exact_plan_no_calls(self):
        p=plan(PROOF)
        self.assertEqual(p['status'],'PLAN_ONLY')
        self.assertEqual(p['question_sha256'],sha(PROOF))
        self.assertEqual([r['id'] for r in p['roles']],list(ROLE_IDS))
        self.assertTrue(p['strict_review'])
        self.assertEqual(p['roles'][4]['mode'],'OPERATOR_OPTION')
    def test_compact_skips_reviewer_and_saves_fixture_call(self):
        p,q=fixture('openai',reply('openai','4'))
        r=run(p,'2+2',council=True)
        self.assertEqual(len(q),1)
        self.assertEqual(r['council']['model_calls_by_actor'],{'research_mathematician':1,'skeptical_reviewer':0})
        self.assertEqual(r['review_gate'],'NOT_REQUESTED')
    def test_force_compact(self):
        p,q=fixture('openai',reply('openai','4'),reply('openai',json.dumps(CLEAR)))
        r=run(p,'2+2',council=True,require_proof_review=True)
        self.assertEqual(r['review_gate'],'PASSED_ADVISORY')
        self.assertEqual(len(q),2)
    def test_separate_provider_phase_isolation(self):
        p,pq=fixture('openai',reply('openai','Wrong: divide by x'),reply('openai','x=0 undefined; false as stated'))
        r,rq=fixture('anthropic',reply('anthropic',json.dumps(ISSUE)),reply('anthropic',json.dumps(CLEAR)))
        out=run(p,PROOF,council=True,reviewer=r)
        self.assertEqual(out['status'],'ANSWER_UNVERIFIED')
        self.assertEqual(out['answer'],'x=0 undefined; false as stated')
        self.assertEqual([a['requested_provider'] for a in out['attempts']],['openai','anthropic','openai','anthropic'])
        self.assertEqual([a['phase'] for a in out['attempts']],['solve','audit','repair','reaudit'])
        self.assertEqual(out['usage']['total_tokens'],60)
        self.assertEqual(len(pq),2); self.assertEqual(len(rq),2)
        self.assertTrue(all('tools' not in q for q in rq))
        self.assertNotIn('Skeptical review',json.dumps(pq))
        self.assertIn('Skeptical review',json.dumps(rq[0]))
        self.assertIn(PROOF,json.dumps(rq[0]))
        self.assertEqual(out['council']['formal_checker'],'NOT_RUN_BY_PROVIDER_LOOP')
    def test_material_not_repaired_stops(self):
        p,_=fixture('openai',reply('openai','Wrong: divide by x'))
        r,_=fixture('anthropic',reply('anthropic',json.dumps(ISSUE)))
        out=run(p,PROOF,council=True,reviewer=r,budget=Budget(max_calls=2))
        self.assertIsNone(out['answer'])
        self.assertEqual(out['review_gate'],'BLOCKED_MATERIAL_FINDING')
        self.assertEqual(len(out['attempts']),2)
    def test_uncertain_reviewer_blocks(self):
        p,_=fixture('openai',reply('openai','draft'))
        r,_=fixture('anthropic',reply('anthropic',json.dumps({'verdict':'UNCERTAIN','findings':[{'location':'claim','issue':'cannot establish hypothesis','impact':'UNCERTAIN'}]})))
        out=run(p,PROOF,council=True,reviewer=r)
        self.assertEqual(out['review_gate'],'BLOCKED_REVIEW_INCOMPLETE')
        self.assertIsNone(out['answer'])
    def test_failed_reviewer_no_fallback(self):
        p,pq=fixture('openai',reply('openai','draft'))
        def failure(*args):raise ProviderError('fixture failure')
        r=Provider('anthropic','fixture',transport=failure)
        out=run(p,PROOF,council=True,reviewer=r)
        self.assertEqual(len(pq),1)
        self.assertEqual(out['status'],'STOPPED')
        self.assertEqual(out['attempts'][-1]['requested_provider'],'anthropic')
        self.assertEqual(out['attempts'][-1]['status'],'FAILED')
    def test_tool_request_from_reviewer_not_dispatched(self):
        p,_=fixture('openai',reply('openai','draft'))
        r,_=fixture('anthropic',response('anthropic'))
        with patch('agent_runtime.dispatch',side_effect=AssertionError('reviewer must not execute tools')):
            out=run(p,PROOF,council=True,reviewer=r)
        self.assertEqual(out['status'],'STOPPED')
        self.assertEqual(out['tools'],[])
    def test_invalid_scope_never_calls(self):
        p,q=fixture('openai')
        r,_=fixture('anthropic')
        with self.assertRaises(ValueError):run(p,PROOF,condition='model_skill',council=True)
        with self.assertRaises(ValueError):run(p,PROOF,reviewer=r)
        self.assertEqual(q,[])
    def test_required_review_budget_exhausted_stops(self):
        p,_=fixture('openai',reply('openai','draft'))
        out=run(p,PROOF,council=True,budget=Budget(max_calls=1))
        self.assertEqual(out['review_gate'],'BLOCKED_REVIEW_INCOMPLETE')
        self.assertEqual(out['status'],'STOPPED')
    def test_shared_token_budget_across_providers(self):
        first=reply('openai','draft');first['usage']={'input_tokens':32,'output_tokens':8,'total_tokens':40}
        second=reply('anthropic',json.dumps(CLEAR));second['usage']={'input_tokens':24,'output_tokens':6}
        p,pq=fixture('openai',first)
        r,rq=fixture('anthropic',second)
        out=run(p,PROOF,council=True,reviewer=r,budget=Budget(max_total_tokens=64,max_output_tokens=32))
        self.assertEqual(out['usage']['total_tokens'],70)
        self.assertEqual(out['stop_reason'],'TOKEN_LIMIT_AFTER_CALL')
        self.assertEqual(out['status'],'STOPPED')
        self.assertEqual(len(pq)+len(rq),2)
    def test_same_requested_model_not_independent(self):
        p,_=fixture('openai',reply('openai','draft'))
        r,_=fixture('openai',reply('openai',json.dumps(CLEAR)))
        out=run(p,PROOF,council=True,reviewer=r)
        self.assertIn('Same requested model',out['proof_review']['scope'])
        self.assertEqual(out['status'],'ANSWER_UNVERIFIED')
    def test_default_no_role_extra_call(self):
        p,q=fixture('openai',reply('openai','draft'))
        out=run(p,PROOF)
        self.assertIsNone(out['council'])
        self.assertEqual(len(q),1)
    def test_fixture_and_live_mix_not_permitted(self):
        p,_=fixture('openai')
        r,_=fixture('anthropic');r.fixture=False
        with self.assertRaises(ValueError):run(p,PROOF,council=True,reviewer=r)

if __name__=='__main__':unittest.main()
