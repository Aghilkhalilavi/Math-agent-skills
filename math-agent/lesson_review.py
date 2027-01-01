#!/usr/bin/env python3
"""Read-only bounded lesson acceptance fixtures; never mutates or trains a skill."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
from math_agent import solve, load_json, InputError

MAX_CASES=12
STATUS={'VERIFIED','REFUTED','UNRESOLVED','UNSUPPORTED'}
CERT={'CERTIFICATE_VALID','NOT_PERFORMED',None}

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)

def fingerprint(job):
    if not isinstance(job,dict) or not isinstance(job.get('kind'),str) or not job['kind']:
        raise InputError('each job must be a typed object with kind')
    return hashlib.sha256(canonical(job).encode()).hexdigest()

def bounded_text(value,name,n):
    if not isinstance(value,str) or not 1<=len(value.strip())<=n:
        raise InputError(f'{name} must be nonempty text of at most {n} characters')
    return value.strip()

def review(data):
    if not isinstance(data,dict) or set(data)!={'lesson_id','rule','failure_signature','applicability','training_jobs','fresh_cases','regression_cases'}:
        raise InputError('unexpected lesson fields')
    lesson=bounded_text(data['lesson_id'],'lesson_id',80)
    bounded_text(data['rule'],'rule',1200);bounded_text(data['failure_signature'],'failure_signature',500);bounded_text(data['applicability'],'applicability',500)
    training=data['training_jobs']; fresh=data['fresh_cases']; regression=data['regression_cases']
    if not all(isinstance(a,list) for a in (training,fresh,regression)) or not 1<=len(training)<=8 or len(fresh)<2 or len(regression)<1 or len(fresh)+len(regression)>MAX_CASES:
        raise InputError('require 1..8 training jobs, >=2 fresh and >=1 regression, at most 12 scored cases')
    seen=set()
    def add(job):
        fp=fingerprint(job)
        if fp in seen: raise InputError('duplicate/overlapping exact job across training or scored sets')
        seen.add(fp);return fp
    for job in training:add(job)
    records=[];ids=set()
    for group,cases in [('fresh',fresh),('regression',regression)]:
        for case in cases:
            if not isinstance(case,dict) or set(case)!={'id','job','expected_status','expected_answer','expected_certificate'}:
                raise InputError('unexpected case fields')
            cid=bounded_text(case['id'],'case id',80)
            if cid in ids: raise InputError('duplicate case id')
            ids.add(cid); fp=add(case['job']);status=case['expected_status'];cert=case['expected_certificate']
            if not isinstance(status,str) or status not in STATUS or (cert is not None and not isinstance(cert,str)) or cert not in CERT:
                raise InputError('invalid expected status or certificate')
            # Validate expected values before execution; never passed to solver.
            canonical(case['expected_answer'])
            records.append((cid,group,fp,case))
    results=[]
    for cid,group,fp,case in records:
        try:
            output=solve(case['job'])
            status=output['status']; answer=output['answer']; certificate=output.get('independent_certificate',{}).get('status')
            passed=(status==case['expected_status'] and canonical(answer)==canonical(case['expected_answer']) and certificate==case['expected_certificate'])
            observed={'status':status,'answer':answer,'certificate':certificate}
        except (ValueError,TypeError,ArithmeticError,OSError,RecursionError) as exc:
            passed=False;observed={'status':'ERROR','error':str(exc)}
        results.append({'id':cid,'group':group,'job_sha256':fp,'pass':passed,'observed':observed})
    passed=sum(r['pass'] for r in results)
    return {'lesson_id':lesson,'status':'READY_FOR_HUMAN_REVIEW' if passed==len(results) else 'REVISE',
            'passed':passed,'total':len(results),'cases':results,'input_sha256':hashlib.sha256(canonical(data).encode()).hexdigest(),
            'rule_applied_to_model':False,'automatic_promotion':False,'model_training':False,
            'scope':'Exact typed fixture comparison only; duplicate detection is syntactic, cases are author-provided, and passing does not prove lesson usefulness, generalization, or human approval.'}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);args=p.parse_args(argv)
    try:
        out=review(load_json(args.input));print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False));return 0 if out['status']=='READY_FOR_HUMAN_REVIEW' else 3
    except (ValueError,TypeError,ArithmeticError,OSError,RecursionError) as exc:
        print(json.dumps({'status':'INVALID_INPUT','error':str(exc)},ensure_ascii=False));return 2
if __name__=='__main__':sys.exit(main())
