#!/usr/bin/env python3
"""Pre-registered four-arm run; rubric read only by grader. Actual run is opt-in."""
from __future__ import annotations
import argparse, json, hashlib, random, re, time, sys, math
from pathlib import Path
from fractions import Fraction
from agent_runtime import run, Budget, CONDITIONS, VERSION, sha
from providers import Provider, ProviderError, PROVIDERS, strict_json
ROOT=Path(__file__).resolve().parent
TASKS=ROOT/'benchmark_tasks.json';RUBRICS=ROOT/'benchmark_rubrics.json'

def sha_file(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load_tasks():
    data=json.loads(TASKS.read_text());ids=[d['id'] for d in data]
    if len(data)!=32 or len(set(ids))!=32 or len({d['question'] for d in data})!=32:raise ValueError('invalid fixed task panel')
    return data

def plan(seed=300):
    tasks=load_tasks();cells=[(t['id'],c) for t in tasks for c in CONDITIONS];random.Random(seed).shuffle(cells)
    return {'version':VERSION,'tasks_sha256':sha_file(TASKS),'rubrics_sha256':sha_file(RUBRICS),'tasks':len(tasks),'cells':len(cells),'order_seed':seed,'order':cells,'conditions':list(CONDITIONS),'exact_tasks':sum(t['grading']=='exact' for t in tasks),'human_rubric_tasks':sum(t['grading']=='human' for t in tasks),'scope':'Agent condition bundles iterative orchestration and access to typed tools; skill is a separate factor. Same model and per-cell budgets; reset history. No blind adjudication or true holdout efficacy until actual execution. Authored development panel.'}

def prompt(t):
    return t['question']+ ('\nReturn ONLY JSON with one field "answer", a rational string (e.g. "2/3") or requested yes/no token.' if t['grading']=='exact' else '\nAnswer with justified reasoning; do not claim unverified proof.')

def execute(provider,path,budget=Budget(),global_calls=512,global_tokens=1_000_000,global_seconds=3600):
    p=plan();ts={t['id']:t for t in load_tasks()};calls=0;tokens=0;start=time.monotonic();done=0;reason='COMPLETE'
    with path.open('x',encoding='utf-8') as f:
        def log(x):f.write(json.dumps(x,ensure_ascii=False,allow_nan=False)+'\n');f.flush()
        log({'type':'header','plan':p,'model':provider.model,'provider':provider.name,'execution_kind':'FIXTURE_TRANSPORT' if provider.fixture else 'LIVE_PROVIDER','budget':budget.__dict__,'global_calls':global_calls,'global_tokens':global_tokens,'global_seconds':global_seconds})
        for task,condition in p['order']:
            if calls>=global_calls or tokens+64>global_tokens or global_seconds-(time.monotonic()-start)<1:reason='GLOBAL_BUDGET';break
            left=min(budget.max_total_tokens,global_tokens-tokens);b=Budget(min(budget.max_calls,global_calls-calls),budget.max_tools,left,min(budget.max_output_tokens,left),min(budget.seconds,global_seconds-(time.monotonic()-start)))
            result=run(provider,prompt(ts[task]),condition,ts[task]['domain'],b)
            log({'type':'run','task':task,'condition':condition,'result':result});done+=1;calls+=len(result['attempts']);u=result['usage']['total_tokens']
            if u is None:reason='USAGE_UNKNOWN';break
            tokens+=u
        log({'type':'end','completed_cells':done,'calls':calls,'known_tokens':tokens,'stop_reason':reason,'elapsed_seconds':round(time.monotonic()-start,6)})
    return {'status':reason,'completed_cells':done,'planned_cells':len(p['order']),'output':str(path)}

def exact_grade(text,expected):
    try:
        o=strict_json(text)
        if not isinstance(o,dict) or set(o)!={'answer'} or not isinstance(o['answer'],str):return False
        a=o['answer'].strip().lower();e=expected.lower()
        if e in ('yes','no'):return a==e
        if not re.fullmatch(r'-?[0-9]{1,60}(?:/[1-9][0-9]{0,59})?',a):return False
        return Fraction(a)==Fraction(e)
    except (ValueError,TypeError,ZeroDivisionError):return False

def grade(path):
    # Only after solver run; not a blind human proof evaluation.
    raw=path.read_bytes()
    if len(raw)>40_000_000:raise ValueError('run log too large')
    recs=[json.loads(line) for line in raw.splitlines() if line.strip()]
    if not recs or recs[0]['type']!='header' or recs[0]['plan']!=json.loads(json.dumps(plan())):raise ValueError('unmatched preregistered plan')
    head=recs[0]; rub={a['id']:a for a in json.loads(RUBRICS.read_text())};tasks={t['id']:t for t in load_tasks()};done=set();cells=[];end=None
    order=[tuple(x) for x in head['plan']['order']]
    if head['execution_kind']!='LIVE_PROVIDER':raise ValueError('fixture records not eligible for model-performance grading')
    for r in recs[1:]:
        if end is not None:raise ValueError('record after end')
        if r.get('type')=='end':end=r;continue
        if r.get('type')!='run':raise ValueError('unexpected log record')
        key=(r['task'],r['condition']);v=r['result']
        if key in done or key[0] not in rub or key[0] not in tasks or key[1] not in CONDITIONS or len(cells)>=len(order) or order[len(cells)]!=key or v.get('execution_kind')!='LIVE_PROVIDER' or v.get('version')!=VERSION or v.get('condition')!=key[1] or v.get('model_requested')!=head['model'] or v.get('provider')!=head['provider']:raise ValueError('duplicate, unknown or mismatched cell/order')
        if v.get('question_sha256')!=sha(prompt(tasks[key[0]])):raise ValueError('question identity mismatch')
        status=v.get('status');answer=v.get('answer');usage=v['usage']['total_tokens'];elapsed=v['elapsed_seconds']
        if status not in ('ANSWER_UNVERIFIED','STOPPED') or (status=='STOPPED' and answer is not None) or (status=='ANSWER_UNVERIFIED' and not isinstance(answer,str)):raise ValueError('inconsistent answer status')
        if usage is not None and (type(usage) is not int or usage<0):raise ValueError('invalid token count')
        if type(elapsed) not in (int,float) or not math.isfinite(elapsed) or elapsed<0:raise ValueError('invalid elapsed time')
        done.add(key);rubric=rub[key[0]];is_exact=rubric['grading']=='exact'
        verdict='PENDING_HUMAN' if not is_exact and answer is not None else 'FAILED_OR_ABSTAINED' if answer is None else 'CORRECT' if exact_grade(answer,rubric['expected']) else 'INCORRECT'
        cells.append({'task':key[0],'condition':key[1],'grading':rubric['grading'],'outcome':verdict,'tokens':usage,'elapsed_seconds':elapsed,'actual_billed_cost_usd':None})
    if end is not None and end.get('completed_cells')!=len(cells):raise ValueError('end record count mismatch')
    complete=end is not None and len(cells)==len(order) and end.get('stop_reason')=='COMPLETE'
    summary={}
    for c in CONDITIONS:
        e=[v for v in cells if v['condition']==c and v['grading']=='exact']; allrows=[v for v in cells if v['condition']==c];ok=sum(v['outcome']=='CORRECT' for v in e)
        summary[c]={'exact_correct':ok,'exact_observed':len(e),'exact_planned':24,'exact_accuracy':ok/24 if len(e)==24 and complete else None,'human_pending':sum(v['outcome']=='PENDING_HUMAN' for v in allrows),'observed_cells':len(allrows),'planned_cells':32,'total_tokens_observed':sum(v['tokens'] for v in allrows) if allrows and all(type(v['tokens']) is int for v in allrows) else None,'actual_billed_cost_usd':None}
    return {'status':'COMPLETE_EXACT' if complete and all(s['exact_observed']==24 for s in summary.values()) else 'INCOMPLETE','summary':summary,'cells':cells,'scope':'Exact-answer evaluation only; frozen question hash, order and terminal count checked; no authenticated provider records or blind proof adjudication. No inferential or causal claim. Missing cells are not fabricated; tool+loop bundled in agent arm.'}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);mode=p.add_mutually_exclusive_group(required=True);mode.add_argument('--plan',action='store_true');mode.add_argument('--run',action='store_true');mode.add_argument('--grade',type=Path);p.add_argument('--provider',choices=PROVIDERS);p.add_argument('--model');p.add_argument('--allow-network',action='store_true');p.add_argument('--allow-paid',action='store_true');p.add_argument('--output',type=Path);p.add_argument('--global-calls',type=int,default=512);p.add_argument('--global-tokens',type=int,default=1000000);p.add_argument('--global-seconds',type=int,default=3600);a=p.parse_args(argv)
    try:
        if a.plan:r=plan()
        elif a.grade:r=grade(a.grade)
        else:
            if not (a.provider and a.model and a.output and 1<=a.global_calls<=512 and 64<=a.global_tokens<=2_000_000 and 1<=a.global_seconds<=7200):raise ValueError('run requires explicit provider/model/output and bounded global budget')
            provider=Provider(a.provider,a.model,allow_network=a.allow_network,allow_paid=a.allow_paid);r=execute(provider,a.output,global_calls=a.global_calls,global_tokens=a.global_tokens,global_seconds=a.global_seconds)
        print(json.dumps(r,ensure_ascii=False,indent=2));return 0
    except (ProviderError,ValueError,OSError,KeyError,TypeError) as e:print(json.dumps({'status':'NOT_RUN','error':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
