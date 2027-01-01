import json
import tempfile
import unittest
from pathlib import Path
from agent_runtime import run, Budget, experience_failures
from proof_review import parse_review
from skill_router import select, render, MAX_CONTEXT
from reviewed_memory import approve, reminders
from test_runtime import fixture,response,PROVIDERS

ROOT=Path(__file__).resolve().parents[1]
ISSUE={'verdict':'ISSUES_FOUND','findings':[{'location':'divide by x','issue':'x may be zero','impact':'MATERIAL'}]}
CLEAR={'verdict':'NO_ISSUE_FOUND','findings':[]}

def reply(name,text,usage=True):
    r=response(name,False,usage)
    if name=='openai':r['output'][0]['content'][0]['text']=text
    elif name=='anthropic':r['content'][0]['text']=text
    elif name=='gemini':r['candidates'][0]['content']['parts'][0]['text']=text
    else:r['message']['content']=text
    return r

class ReviewTests(unittest.TestCase):
    def test_all_provider_flows(self):
        for name in PROVIDERS:
            with self.subTest(name=name):
                p,q=fixture(name,reply(name,'Draft: divide by x'),reply(name,json.dumps(ISSUE)),reply(name,'Revision: split x=0'),reply(name,json.dumps(CLEAR)))
                r=run(p,'Prove a theorem',proof_review=True)
                self.assertEqual(r['status'],'ANSWER_UNVERIFIED')
                self.assertEqual(r['answer'],'Revision: split x=0')
                self.assertEqual(r['proof_review']['draft'],'Draft: divide by x')
                self.assertEqual(r['proof_review']['status'],'REVISED_NO_ISSUE_FOUND')
                self.assertEqual([x['phase'] for x in r['attempts']],['solve','audit','repair','reaudit'])
                self.assertEqual(r['usage']['total_tokens'],60)
                self.assertTrue(all('tools' not in x for x in q[1:]))
                self.assertIn('Logic-chain audit',json.dumps(q[1]))
                self.assertIn('Revision: split x=0',json.dumps(q[3]))
                self.assertNotEqual(r['proof_review']['draft_sha256'],r['proof_review']['revision_sha256'])
                self.assertEqual(r['proof_review']['audits'][1]['candidate_sha256'],r['proof_review']['revision_sha256'])
    def test_no_issue_no_repair(self):
        p,q=fixture('openai',reply('openai','draft'),reply('openai',json.dumps(CLEAR)))
        r=run(p,'proof',proof_review=True)
        self.assertEqual(len(q),2);self.assertEqual(r['proof_review']['status'],'NO_ISSUE_FOUND')
        self.assertEqual(r['status'],'ANSWER_UNVERIFIED')
    def test_uncertain_does_not_trigger_repair(self):
        verdict=dict(verdict='UNCERTAIN',findings=[dict(location='lemma',issue='missing source',impact='UNCERTAIN')])
        p,q=fixture('openai',reply('openai','draft'),reply('openai',json.dumps(verdict)))
        r=run(p,'proof',proof_review=True)
        self.assertEqual(r['proof_review']['status'],'UNCERTAIN');self.assertEqual(len(q),2)
    def test_budget_bound(self):
        for calls,status in [(1,'DRAFT_NOT_AUDITED'),(2,'ISSUES_FOUND_UNREPAIRED'),(3,'REPAIRED_NOT_REAUDITED')]:
            p,q=fixture('openai',reply('openai','draft'),reply('openai',json.dumps(ISSUE)),reply('openai','revision'))
            r=run(p,'proof',budget=Budget(max_calls=calls),proof_review=True)
            self.assertEqual(len(q),calls);self.assertEqual(r['stop_reason'],'CALL_LIMIT');self.assertEqual(r['proof_review']['status'],status)
        p,q=fixture('openai',reply('openai','draft'),reply('openai',json.dumps(ISSUE),False))
        r=run(p,'proof',proof_review=True);self.assertIsNone(r['usage']['total_tokens']);self.assertEqual(r['proof_review']['status'],'USAGE_UNKNOWN');self.assertEqual(len(q),2)
    def test_review_tool_request_and_malformed(self):
        for wire,status in [(response('openai'), 'UNEXPECTED_TOOL_REQUEST'),(reply('openai','not JSON'),'INVALID_AUDIT')]:
            p,q=fixture('openai',reply('openai','draft'),wire)
            r=run(p,'proof',proof_review=True)
            self.assertEqual(r['proof_review']['status'],status);self.assertEqual(r['tools'],[]);self.assertEqual(r['answer'],'draft')
    def test_no_skill_leak_and_explicit_opt_in(self):
        p,q=fixture('openai',reply('openai','draft'),reply('openai',json.dumps(CLEAR)))
        r=run(p,'proof','agent',proof_review=True);self.assertNotIn('Logic-chain audit',q[1]['instructions']);self.assertEqual(r['supplemental_skills'],[])
        p,q=fixture('openai',reply('openai','draft'));r=run(p,'proof','model_skill')
        self.assertEqual(len(q),1);self.assertEqual(r['proof_review']['status'],'NOT_REQUESTED')
        self.assertEqual(r['supplemental_skills'],['proof-audit'])
        with self.assertRaises(ValueError):run(p,'proof','model',proof_review=True)
    def test_bad_review_schema(self):
        for x in ['{"verdict":"NO_ISSUE_FOUND","verdict":"UNCERTAIN","findings":[]}', '{"verdict":"ISSUES_FOUND","findings":[]}', '{"verdict":"VERIFIED","findings":[]}', '{"verdict":"NO_ISSUE_FOUND","findings":[],"command":"run"}', json.dumps(dict(verdict='UNCERTAIN',findings=[]))]:
            with self.subTest(x=x),self.assertRaises(ValueError):parse_review(x)
    def test_reaudit_detects_remaining_gap(self):
        p,q=fixture('openai',reply('openai','draft'),reply('openai',json.dumps(ISSUE)),reply('openai','revision'),reply('openai',json.dumps(ISSUE)))
        r=run(p,'proof',proof_review=True)
        self.assertEqual(r['proof_review']['status'],'REVISED_ISSUES_FOUND');self.assertEqual(len(q),4)
    def test_previous_experience(self):
        p,q=fixture('openai',response('openai',tool='shell'),reply('openai','draft'))
        r=run(p,'basis');r['version']='3.1.0'
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'prior.json';f.write_text(json.dumps(r))
            self.assertEqual(len(experience_failures(f,'basis')),0)

class ProcedureTests(unittest.TestCase):
    def test_persian_vowels_preserve_proof_routing(self):
        plain = select('ترمیم برهان ناقص و رد قضیه با مثال نقض')
        marked = select('ترمیمِ برهانِ ناقص و ردِ قضیه با مثالِ نقض')
        self.assertEqual(marked, plain)
        self.assertEqual(marked.supplements, ('proof-audit', 'counterexample', 'proof-repair'))

    def test_scope_and_normalization(self):
        s=select('اصلاح اثبات ناقص و مثال نقض در منیفلد')
        self.assertEqual(s.supplements,('proof-audit','counterexample','proof-repair'))
        self.assertFalse(select('تغییر پایه را توضیح بده').supplements)
        self.assertFalse(select('proofreading a manuscript').supplements)
        self.assertIn('Logic-chain audit',render(s))
        self.assertIn('Counterexample',render(s));self.assertIn('Repair',render(s))
    def test_maximum_combination(self):
        s=select('کتاب کنکور PDF را بررسی کن؛ هندسه جبر خطی اثبات ناقص و مثال نقض با منابع')
        self.assertLessEqual(len(render(s)),MAX_CONTEXT)
        self.assertIn('book',s.roles);self.assertIn('exam',s.roles)

class RuleTests(unittest.TestCase):
    def test_basis_fixed_rule_approval_and_scope(self):
        fixture_path=ROOT/'examples'/'15-basis-lesson.json'
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'approved.json'
            with self.assertRaises(ValueError):approve(fixture_path,out)
            self.assertEqual(approve(fixture_path,out,True)['fixture_passes'],3)
            ids,text=reminders(out,['linear'])
            self.assertEqual(ids,('basis-column-reconstruction',));self.assertIn('columns',text[0])
            self.assertEqual(reminders(out,['geometry']),((),()))
            a=json.loads(out.read_text());a['version']='3.1.0';out.write_text(json.dumps(a))
            with self.assertRaises(ValueError):reminders(out,['linear'])
    def test_prior_geometry_approval(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'approved.json'
            approve(ROOT/'examples'/'14-lesson-review.json',out,True)
            a=json.loads(out.read_text());a['version']='3.1.0';out.write_text(json.dumps(a))
            self.assertEqual(reminders(out,['geometry'])[0],('regular-level-conditions',))
if __name__=='__main__':unittest.main()
