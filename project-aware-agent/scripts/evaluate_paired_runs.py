#!/usr/bin/env python3
"""Summarize declared 2x2 paired results; never run a model or authenticate scores/usage."""
import argparse, json, sys
from pathlib import Path
CONDITIONS=('model','model_skill','agent','agent_skill')
def summarize(data):
    if not isinstance(data,dict) or set(data)!={'tasks','runs'}: raise ValueError('expected tasks and runs')
    tasks=data['tasks']; runs=data['runs']
    if not isinstance(tasks,list) or not 1<=len(tasks)<=1000 or any(not isinstance(t,str) or not t.strip() or len(t)>160 for t in tasks) or len(set(tasks))!=len(tasks): raise ValueError('unique bounded task IDs required')
    if not isinstance(runs,list) or len(runs)>4000: raise ValueError('invalid runs')
    rec={}
    for r in runs:
        if not isinstance(r,dict) or set(r)!={'task','condition','outcome','tokens','review_locator','usage_locator'}: raise ValueError('invalid run fields')
        t,c=r['task'],r['condition']; out=r['outcome']; tok=r['tokens']
        if t not in tasks or c not in CONDITIONS or out not in ('correct','incorrect','abstained','failed') or (t,c) in rec: raise ValueError('unknown/duplicate run or outcome')
        if not isinstance(r['review_locator'],str) or not r['review_locator'].strip(): raise ValueError('review locator required')
        if tok is not None and (type(tok) is not int or not 0<=tok<=10**12 or not isinstance(r['usage_locator'],str) or not r['usage_locator'].strip()): raise ValueError('measured usage requires bounded integer and locator')
        rec[t,c]=r
    missing=[{'task':t,'condition':c} for t in tasks for c in CONDITIONS if (t,c) not in rec]
    if missing: return {'status':'INCOMPLETE','missing':missing,'scope':'No complete paired comparison; missing runs must not be silently excluded.'}
    n=len(tasks); result={}
    for c in CONDITIONS:
        rows=[rec[t,c] for t in tasks]; correct=sum(r['outcome']=='correct' for r in rows)
        tok=sum(r['tokens'] for r in rows) if all(r['tokens'] is not None for r in rows) else None
        result[c]={'correct':correct,'total':n,'accuracy':correct/n,'outcomes':{o:sum(r['outcome']==o for r in rows) for o in ('correct','incorrect','abstained','failed')},'reported_tokens':tok,'tokens_per_correct':tok/correct if tok is not None and correct else None}
    def effect(a,b):
        return {'improved':sum(rec[t,a]['outcome']!='correct' and rec[t,b]['outcome']=='correct' for t in tasks),'worsened':sum(rec[t,a]['outcome']=='correct' and rec[t,b]['outcome']!='correct' for t in tasks),'delta_accuracy':result[b]['accuracy']-result[a]['accuracy']}
    return {'status':'DECLARED_RESULTS_ONLY','n':n,'conditions':result,'skill_without_agent':effect('model','model_skill'),'skill_with_agent':effect('agent','agent_skill'),'agent_without_skill':effect('model','agent'),'agent_with_skill':effect('model_skill','agent_skill'),'scope':'Caller-reported outcomes and usage; no model, independent review, authenticated records or causal conclusion.'}
def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('input',type=Path); a=p.parse_args()
    try:
        with a.input.open('rb') as f: raw=f.read(4*1024*1024+1)
        if len(raw)>4*1024*1024: raise ValueError('input too large')
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d: raise ValueError('duplicate key')
                d[k]=v
            return d
        o=summarize(json.loads(raw,object_pairs_hook=unique)); print(json.dumps(o,indent=2)); return 2 if o['status']=='INCOMPLETE' else 0
    except (OSError,ValueError,TypeError,RecursionError) as e:
        print(json.dumps({'status':'INVALID_INPUT','error':str(e)})); return 1
if __name__=='__main__': sys.exit(main())
