import json, os, sys, unittest, tempfile
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from providers import Provider, ProviderError, PROVIDERS
from agent_runtime import run, Budget, dispatch, skill_text, experience_failures
JOB={'kind':'change_basis','basis':[[1,0],[1,1]],'vector':[3,2]}
ARGS={'job_json':json.dumps(JOB)}
def response(name,call=True,usage=True,args=ARGS,tool='solve_math'):
    if name=='openai':
        r={'status':'completed','id':'r','output':[{'type':'function_call','call_id':'c','name':tool,'arguments':json.dumps(args)}] if call else [{'type':'message','content':[{'type':'output_text','text':'{"answer":"1"}'}]}]}
        if usage:r['usage']={'input_tokens':10,'output_tokens':5,'total_tokens':15}
    elif name=='anthropic':
        r={'stop_reason':'tool_use' if call else 'end_turn','content':[{'type':'tool_use','id':'c','name':tool,'input':args}] if call else [{'type':'text','text':'{"answer":"1"}'}]}
        if usage:r['usage']={'input_tokens':10,'output_tokens':5}
    elif name=='gemini':
        r={'candidates':[{'finishReason':'STOP','content':{'role':'model','parts':[{'functionCall':{'id':'c','name':tool,'args':args}}] if call else [{'text':'{"answer":"1"}'}]}}]}
        if usage:r['usageMetadata']={'promptTokenCount':10,'candidatesTokenCount':5,'totalTokenCount':15}
    else:
        r={'done':True,'done_reason':'stop','message':{'role':'assistant','content':'','tool_calls':[{'function':{'name':tool,'arguments':args}}]} if call else {'role':'assistant','content':'{"answer":"1"}'}}
        if usage:r.update(prompt_eval_count=10,eval_count=5)
    return r
def fixture(name,*replies):
    requests=[];it=iter(replies)
    def transport(url,data,headers,timeout):
        requests.append(data);return next(it)
    return Provider(name,'fixture',transport=transport),requests
class RuntimeTests(unittest.TestCase):
    def test_native_round_trip(self):
        for name in PROVIDERS:
            with self.subTest(provider=name):
                p,q=fixture(name,response(name),response(name,False));r=run(p,'change basis','agent_skill')
                self.assertEqual(r['status'],'ANSWER_UNVERIFIED');self.assertEqual(r['usage']['total_tokens'],30);self.assertEqual(r['usage']['status'],'FIXTURE')
                self.assertEqual(len(r['tools']),1);self.assertNotEqual(r['tools'][0]['result']['status'],'ERROR')
                self.assertIn('tools',q[0]);self.assertIn('solve_math',json.dumps(q[1]))
                self.assertIn({'openai':'function_call_output','anthropic':'tool_result','gemini':'functionResponse','ollama':'tool_name'}[name],json.dumps(q[1]))
    def test_four_conditions_separate(self):
        for condition,want_skill,want_tool in [('model',False,False),('model_skill',True,False),('agent',False,True),('agent_skill',True,True)]:
            p,q=fixture('openai',response('openai',False));r=run(p,'basis',condition)
            self.assertEqual(r['skill_loaded'],want_skill);self.assertEqual('tools' in q[0],want_tool);self.assertEqual(len(q),1)
            self.assertEqual(r['skill_characters']>0,want_skill)
    def test_no_optin(self):
        with patch.dict(os.environ,{},clear=True):
            for name in PROVIDERS:
                with self.assertRaises(ProviderError):Provider(name,'fixture')
                with self.assertRaises(ProviderError):Provider(name,'fixture',allow_network=True)
            with self.assertRaises(ProviderError):Provider('openai','fixture',allow_network=True,allow_paid=True)
    def test_no_escape(self):
        with self.assertRaises(ValueError):Provider('gemini','../../../etc/passwd',transport=lambda *_:None)
        for arg in [{'job_json':'{"kind":"shell","command":"whoami"}'},{'job_json':'{"kind":"x","kind":"y"}'},{'job_json':'{"kind":"x","x":NaN}'},{'job_json':'[]'}, {'job_json':'{}','cmd':'whoami'}]:
            self.assertIn(dispatch(arg)['status'],('ERROR','UNSUPPORTED'))
    def test_duplicate_reordered_json(self):
        a={'job_json':json.dumps(dict(reversed(list(JOB.items()))))}
        p,q=fixture('openai',response('openai'),response('openai',args=a),response('openai',False))
        r=run(p,'basis');self.assertEqual(r['tools'][1]['result']['status'],'ERROR');self.assertIn('duplicate',r['tools'][1]['result']['error'])
    def test_budget_and_unknown(self):
        for kwargs,reason in [({'max_calls':1},'CALL_LIMIT'),({'max_tools':0},'TOOL_LIMIT')]:
            p,q=fixture('openai',response('openai'));r=run(p,'basis',budget=Budget(**kwargs));self.assertEqual(r['stop_reason'],reason);self.assertEqual(len(r['tools']),0)
        p,q=fixture('openai',response('openai',usage=False));r=run(p,'basis');self.assertEqual(r['stop_reason'],'USAGE_UNKNOWN');self.assertIsNone(r['usage']['total_tokens'])
    def test_bad_arguments(self):
        p,q=fixture('gemini',response('gemini',args={'job_json':float('nan')}));r=run(p,'basis');self.assertEqual(r['stop_reason'],'PROVIDER_FAILURE')
    def test_unknown_tool(self):
        p,q=fixture('openai',response('openai',tool='shell'),response('openai',False));self.assertEqual(run(p,'basis')['tools'][0]['result']['status'],'ERROR')
    def test_experience_explicit(self):
        p,q=fixture("openai",response("openai",tool="shell"),response("openai",False));r=run(p,"basis")
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"old.json";path.write_text(json.dumps(r));failed=experience_failures(path,"basis")
            self.assertEqual(len(failed),0)
            with self.assertRaises(ValueError):experience_failures(path,"other question")
            p,q=fixture("openai",response("openai",tool="shell"),response("openai",False));r=run(p,"basis",known_failed=failed)
            self.assertIn("allowlisted",r["tools"][0]["result"]["error"])
    def test_skill_focus(self):
        for domain in ['linear','analysis','geometry','proof','teaching','general']:
            self.assertTrue(0<len(skill_text(domain))<7500)
        self.assertNotEqual(skill_text('geometry'),skill_text('linear'))
if __name__=='__main__':unittest.main()
