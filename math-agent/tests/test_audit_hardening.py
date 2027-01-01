import json, sys, tempfile, unittest
from pathlib import Path
from agent_runtime import run,dispatch,experience_failures,sha,VERSION
from skill_router import select,render,MAX_CONTEXT
from test_runtime import fixture,response,JOB
from test_upgrade320 import reply,CLEAR
import benchmark

class Hardening(unittest.TestCase):
    def test_inflected_manifold(self): self.assertEqual(select('منیفلدها').primary,'geometry')
    def test_eigenvalues(self): self.assertEqual(select('Find all eigenvalues of A').primary,'linear')
    def test_no_teaching(self): self.assertNotIn('teaching',select('بدون توضیح ماتریس را بده').domains)
    def test_latex_format(self): self.assertEqual(select('جواب معادله را بررسی کن و LaTeX بده').primary,'analysis')
    def test_universal_audit(self): self.assertIn('proof-audit',select('آیا هر ماتریس قطری پذیر است؟').supplements)
    def test_mixed_domains(self):
        s=select('کتاب کنکور PDF را بررسی کن؛ هندسه جبر خطی اثبات ناقص و مثال نقض با منابع')
        self.assertIn('geometry',s.domains);self.assertIn('linear',s.domains);self.assertIn('proof',s.domains);self.assertLessEqual(len(render(s)),MAX_CONTEXT)
    def test_compact(self):
        for q in ['2+2','2-2']: self.assertLess(len(render(select(q))),250)
    def test_bound_and_conflict(self):
        a=dispatch({'job_json':json.dumps(JOB)})['answer']
        for cand,status in [(a,'TYPED_OUTPUT_MATCH'),({'false':'yes'},'TYPED_ANSWER_CONFLICT')]:
            p,q=fixture('openai',response('openai'),reply('openai',json.dumps({'tool_call_id':'1:c','answer':cand})))
            r=run(p,'change basis',require_binding=True)
            self.assertEqual(r['final_evidence']['status'],status)
            self.assertEqual(r['answer'] is None,status!='TYPED_OUTPUT_MATCH')
            self.assertIn('binding_call_id',json.dumps(q[1]))
    def test_unbound_gate(self):
        for strict in (True,False):
            p,_=fixture('openai',response('openai'),reply('openai','wrong answer'))
            r=run(p,'change basis',require_binding=strict)
            self.assertEqual(r['answer'] is None,strict)
            self.assertEqual(r['final_evidence']['status'],'UNBOUND_TEXT')
    def test_audit_actual_evidence(self):
        p,q=fixture('openai',response('openai'),reply('openai','draft'),reply('openai',json.dumps(CLEAR)))
        r=run(p,'basis',proof_review=True)
        self.assertIn('CERTIFICATE_VALID',json.dumps(q[2]))
        self.assertEqual(r['status'],'ANSWER_UNVERIFIED')
    def test_truncated_usage(self):
        z=response('openai',False);z['status']='incomplete';z['usage']={'input_tokens':75,'output_tokens':23,'total_tokens':98}
        p,_=fixture('openai',z);r=run(p,'basis')
        self.assertEqual(r['usage']['total_tokens'],98);self.assertEqual(r['status'],'STOPPED')
    def test_frozen_hash_and_stopped(self):
        plan=benchmark.plan();tid,c=plan['order'][0];task=next(t for t in benchmark.load_tasks() if t['id']==tid)
        head={'type':'header','plan':plan,'execution_kind':'LIVE_PROVIDER','model':'fixture','provider':'openai'}
        v={'execution_kind':'LIVE_PROVIDER','version':VERSION,'condition':c,'provider':'openai','model_requested':'fixture','question_sha256':'invalid','status':'STOPPED','answer':None,'usage':{'total_tokens':0},'elapsed_seconds':0}
        row={'type':'run','task':tid,'condition':c,'result':v}
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'a.jsonl'
            def write():f.write_text(json.dumps(head)+'\n'+json.dumps(row)+'\n')
            write()
            with self.assertRaises(ValueError):benchmark.grade(f)
            v['question_sha256']=sha(benchmark.prompt(task));v['answer']='bad';write()
            with self.assertRaises(ValueError):benchmark.grade(f)
            v['answer']=None;write();self.assertEqual(benchmark.grade(f)['status'],'INCOMPLETE')
    def test_hard_geometry_fault_injection(self):
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'examples'))
        from hard_geometry_comparison import compare
        d=compare();self.assertEqual([r['wrong_answer_delivered'] for r in d['four_conditions']],[True,True,False,False])
        for key,point,K in [('correct_binding_controls',[1,-1],'11/36'),('question_mismatch_control',[0,0],'-1')]:
            self.assertEqual(len(d[key]),2)
            for record in d[key]:
                self.assertEqual(record['point'],point)
                self.assertEqual(record['K'],K)
                self.assertEqual(record['status'],'ANSWER_UNVERIFIED')
                self.assertEqual(record['evidence']['status'],'TYPED_OUTPUT_MATCH')
