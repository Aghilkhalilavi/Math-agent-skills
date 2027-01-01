"""Regression tests for metering integrity; no external provider calls."""
import unittest
from providers import usage_of
from agent_runtime import run
from test_runtime import fixture, response

class UsageIntegrity(unittest.TestCase):
    def test_openai_total_below_sum_is_unknown(self):
        r={'usage':{'input_tokens':100,'output_tokens':20,'total_tokens':1}}
        self.assertIsNone(usage_of('openai',r).total_tokens)

    def test_openai_invalid_explicit_total_is_unknown(self):
        for v in (None,False,-1,'120',1.5):
            with self.subTest(v=v):
                self.assertIsNone(usage_of('openai',{'usage':{'input_tokens':100,'output_tokens':20,'total_tokens':v}}).total_tokens)

    def test_openai_missing_total_can_derive(self):
        self.assertEqual(usage_of('openai',{'usage':{'input_tokens':100,'output_tokens':20}}).total_tokens,120)

    def test_gemini_does_not_infer_missing_or_contradictory_total(self):
        for u in ({'promptTokenCount':100,'candidatesTokenCount':20},
                  {'promptTokenCount':100,'candidatesTokenCount':20,'totalTokenCount':101}):
            self.assertIsNone(usage_of('gemini',{'usageMetadata':u}).total_tokens)

    def test_valid_four_provider_totals(self):
        self.assertEqual(usage_of('openai',{'usage':{'input_tokens':100,'output_tokens':20,'total_tokens':120}}).total_tokens,120)
        self.assertEqual(usage_of('gemini',{'usageMetadata':{'promptTokenCount':100,'candidatesTokenCount':20,'totalTokenCount':150}}).total_tokens,150)
        self.assertEqual(usage_of('anthropic',{'usage':{'input_tokens':4,'cache_read_input_tokens':5,'cache_creation_input_tokens':6,'output_tokens':3}}).total_tokens,18)
        self.assertEqual(usage_of('ollama',{'prompt_eval_count':10,'eval_count':3}).total_tokens,13)

    def test_bad_usage_cannot_dispatch_tool(self):
        wire=response('openai')
        wire['usage']={'input_tokens':100,'output_tokens':20,'total_tokens':1}
        p,requests=fixture('openai',wire)
        r=run(p,'change basis')
        self.assertEqual(r['stop_reason'],'USAGE_UNKNOWN')
        self.assertEqual(len(r['tools']),0)
        self.assertEqual(len(requests),1)
