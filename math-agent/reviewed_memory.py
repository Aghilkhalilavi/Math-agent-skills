#!/usr/bin/env python3
"""Explicit cross-question reminders: fixed rule catalog, verified fixtures, no arbitrary prompt memory."""
from __future__ import annotations
import argparse, hashlib, json, stat, sys
from pathlib import Path
from lesson_review import review, canonical
from providers import strict_json
VERSION='3.2.0'
RULES={'regular-level-conditions':{'domain':'geometry','text':'For a real polynomial level curve, test membership first; when the derivative vanishes, the regular-level theorem is inconclusive. Do not infer non-manifoldness from it.'}}
RULES['basis-column-reconstruction']={'domain':'linear','text':'For a square change-of-basis problem, form P with basis vectors as columns in the stated order, check invertibility, solve P*c=v exactly, and reconstruct v. From basis coordinates to standard coordinates, multiply by P, not P inverse. Do not equate independent vectors with an orthonormal basis.'}
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def load(path):
    if path.is_symlink() or not stat.S_ISREG(path.stat().st_mode) or path.stat().st_size>100_000:raise ValueError('bounded regular JSON file required')
    return strict_json(path.read_text(encoding='utf-8'),100_000)
def validate_fixture(data):
    if not isinstance(data,dict) or data.get('lesson_id') not in RULES:raise ValueError('unknown approved rule catalog identifier')
    result=review(data)
    if result['status']!='READY_FOR_HUMAN_REVIEW':raise ValueError('fixture review failed')
    # This catalog entry requires actual independent certificates and both critical/regular fresh cases.
    fresh=[x for x in result['cases'] if x['group']=='fresh']
    if any(x['observed']['certificate']!='CERTIFICATE_VALID' for x in result['cases']):raise ValueError('independent typed certificate required')
    if data['lesson_id']=='basis-column-reconstruction':
        from fractions import Fraction
        if not all(c['job']['kind']=='change_basis' for c in data['fresh_cases']):raise ValueError('fresh basis fixtures required')
        if any(c['observed']['status']!='VERIFIED' for c in fresh):raise ValueError('verified unique basis coordinates required')
        if not any(Fraction(v).denominator>1 for c in fresh for v in c['observed']['answer']['coordinates']):raise ValueError('fractional coordinates required')
        # A non-symmetric basis distinguishes row vs column conventions.
        if not any(any(m[i][j]!=m[j][i] for i in range(len(m)) for j in range(len(m))) for m in (c['job']['basis'] for c in data['fresh_cases'])):raise ValueError('non-symmetric basis case required')
        return result
    observed={x['observed']['answer'].get('classification') for x in fresh if isinstance(x['observed']['answer'],dict)}
    if not {'CRITICAL_ON_LEVEL','REGULAR_ON_LEVEL'}<=observed:raise ValueError('critical and regular fresh cases required')
    if not all(c['job']['kind']=='implicit_curve' for c in data['fresh_cases']):raise ValueError('fixture outside rule applicability')
    return result
def approve(fixture,output,acknowledge=False):
    if acknowledge is not True:raise ValueError('explicit human approval acknowledgment required')
    source=load(fixture);out=validate_fixture(source)
    record={'version':VERSION,'rule_id':source['lesson_id'],'fixture':source,'fixture_sha256':digest(source),'approval':'USER_ACKNOWLEDGED','scope':'record is not authenticated; only fixed catalog text can be injected, and fixture is rerun on use'}
    with output.open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
    return {'status':'RECORDED','rule_id':record['rule_id'],'fixture_passes':out['passed'],'fixture_total':out['total'],'model_training':False,'automatic_promotion':False}
def reminders(path,domains):
    r=load(path)
    if not isinstance(r,dict) or set(r)!={'version','rule_id','fixture','fixture_sha256','approval','scope'} or r['version'] not in ('3.1.0',VERSION) or r['approval']!='USER_ACKNOWLEDGED' or r['rule_id'] not in RULES:raise ValueError('invalid approval record')
    if not isinstance(r['fixture'],dict) or r['fixture'].get('lesson_id')!=r['rule_id'] or digest(r['fixture'])!=r['fixture_sha256']:raise ValueError('fixture identity mismatch')
    if r['version']=='3.1.0' and r['rule_id']!='regular-level-conditions':raise ValueError('rule unavailable in record version')
    rule=RULES[r['rule_id']]
    if rule['domain'] not in domains:return (),()
    validate_fixture(r['fixture'])
    return (r['rule_id'],),(rule['text'],)
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('fixture',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--acknowledge-review',action='store_true');a=p.parse_args(argv)
    try:print(json.dumps(approve(a.fixture,a.output,a.acknowledge_review),ensure_ascii=False,indent=2));return 0
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError,RecursionError) as e:print(json.dumps({'status':'NOT_RECORDED','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
