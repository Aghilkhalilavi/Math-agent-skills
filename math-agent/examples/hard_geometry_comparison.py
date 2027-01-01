"""Reproducible fault-injection comparison, no live model or paid requests.
The fixture deliberately emits wrong answers; NOT an accuracy benchmark.
"""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from agent_runtime import run, CONDITIONS
from providers import Provider
from math_agent import solve
from skill_router import select,render
import sympy as sp

QUESTION='برای سطح z=x^3+xy+y^2 در نقطهٔ (1,-1,1)، متریک القایی و انحنای گاوسی را دقیق به دست آورید؛ هموار بودن سطح و علامت انحنا را اثبات کنید.'
JOB={'kind':'graph_geometry','coefficients':[1,0,0,0,0,1,1,0,0,0],'point':[1,-1]}
def fixture(replies):
    actual=[]; seq=iter(replies)
    def transport(url,data,headers,timeout):
        actual.append(data);return next(seq)
    return Provider('openai','fixture',transport=transport),actual
def msg(s):
    return {'status':'completed','id':'r','output':[{'type':'message','content':[{'type':'output_text','text':s}]}],'usage':{'input_tokens':10,'output_tokens':5,'total_tokens':15}}
def tool(job=JOB):
    return {'status':'completed','id':'r','output':[{'type':'function_call','call_id':'c','name':'solve_math','arguments':json.dumps({'job_json':json.dumps(job)})}],'usage':{'input_tokens':10,'output_tokens':5,'total_tokens':15}}
def compare():
    exact=solve(JOB); assert exact['independent_certificate']['status']=='CERTIFICATE_VALID'
    x,y=sp.symbols('x y'); X=sp.Matrix([x,y,x**3+x*y+y*y])
    Xu,Xv=X.diff(x),X.diff(y)
    I=sp.Matrix([[a.dot(b) for b in (Xu,Xv)] for a in (Xu,Xv)])
    n=Xu.cross(Xv); N=n/sp.sqrt(n.dot(n)); II=sp.Matrix([[X.diff(a,b).dot(N) for b in (x,y)] for a in (x,y)])
    at={x:1,y:-1}; S=sp.simplify(I.subs(at).inv()*II.subs(at))
    K=sp.simplify(S.det()); H=sp.simplify(sp.trace(S)/2)
    assert K==sp.Rational(11,36) and H==13/(6*sp.sqrt(6))
    assert str(K)==exact['answer']['gaussian_curvature']
    rows=[]
    for c in CONDITIONS:
        ag=c in ('agent','agent_skill')
        wrong={**exact['answer'],'gaussian_curvature':'11/6'}
        draft=json.dumps({'tool_call_id':'1:c','answer':wrong}) if ag else 'K = 11/6'
        p,requests=fixture([tool(),msg(draft)] if ag else [msg(draft)])
        result=run(p,QUESTION,c,require_binding=ag)
        rows.append(dict(condition=c,skill_characters=result['skill_characters'],roles=result['selected_skills'],domains=result['selected_domains'],supplements=result['supplemental_skills'],fixture_calls=len(requests),actual_local_tool_calls=len(result['tools']),tool_certificates=[t['result']['independent_certificate']['status'] for t in result['tools']],status=result['status'],evidence=result['final_evidence'],wrong_answer_delivered=result['answer'] is not None,fixture_elapsed_seconds=result['elapsed_seconds'],live_model_tokens=None,live_model_cost=None,live_model_accuracy=None))
    # Positive binding control and a semantic negative control: a valid
    # certificate for a different point must never establish the original claim.
    correct_controls=[]; mismatch_controls=[]
    other_job={**JOB,'point':[0,0]}
    other=solve(other_job)
    assert other['independent_certificate']['status']=='CERTIFICATE_VALID'
    assert other['answer']['gaussian_curvature']=='-1'
    for condition in ('agent','agent_skill'):
        for job,answer,controls in ((JOB,exact['answer'],correct_controls),(other_job,other['answer'],mismatch_controls)):
            p,_=fixture([tool(job),msg(json.dumps({'tool_call_id':'1:c','answer':answer}))])
            good=run(p,QUESTION,condition,require_binding=True)
            assert good['status']=='ANSWER_UNVERIFIED' and good['final_evidence']['status']=='TYPED_OUTPUT_MATCH'
            controls.append(dict(condition=condition,point=job['point'],K=answer['gaussian_curvature'],status=good['status'],evidence=good['final_evidence']))
    locked_controls=[]
    for condition in ('agent','agent_skill'):
        for job,answer in ((JOB,exact['answer']),(other_job,other['answer'])):
            p,_=fixture([tool(job),msg(json.dumps({'tool_call_id':'1:c','answer':answer}))])
            locked=run(p,QUESTION,condition,trusted_job=JOB)
            assert locked['status']==('ANSWER_UNVERIFIED' if job==JOB else 'STOPPED')
            locked_controls.append(dict(condition=condition,point=job['point'],status=locked['status'],evidence=locked['final_evidence'],tool_result_status=locked['tools'][0]['result']['status']))
    assert [r['wrong_answer_delivered'] for r in rows]==[True,True,False,False]
    return {'experiment':'DELIBERATE_FAULT_FIXTURE_NOT_LIVE_MODEL_EVALUATION','question':QUESTION,'exact_result':exact,'independent_parametric_check':{'I':str(I.subs(at)),'II':str(sp.simplify(II.subs(at))),'K':str(K),'H':str(H),'principal_curvatures':sorted(map(str,S.eigenvals())),'global_K':str(sp.factor(II.det()/I.det()))},'four_conditions':rows,'valid_binding_control':correct_controls[-1]['evidence'],'correct_binding_controls':correct_controls,'question_mismatch_control':mismatch_controls,'operator_locked_controls':locked_controls,'limitations':'Same authored fault, no generated model outputs or real token counts. Agent arms opt into typed binding; free-text proof and question correspondence unverified. The local adapter checks metric, Hessian, gradient and K, not H, principal curvatures or global classification. No statistical accuracy/cost inference.'}
if __name__=='__main__':print(json.dumps(compare(),ensure_ascii=False,indent=2))
