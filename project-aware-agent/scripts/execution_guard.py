#!/usr/bin/env python3
"""Guarded project lifecycle. Trusted host supplies plan, edits and specialist judgments.
No network, background work, automatic installation or untrusted command execution.
"""
from __future__ import annotations
import argparse, hashlib, json, os, re, shutil, stat, subprocess, sys, unicodedata, zipfile
from pathlib import Path
import project_core as c

STEPS=('RECEIVED','CONTEXT_RESOLVED','BASELINE_VERIFIED','PLANNED','RESEARCHED','IMPLEMENTED','BUILT','VALIDATED','REVIEWED','PACKAGED','STATE_COMMITTED')
INTERRUPTS=('BLOCKED','PARTIAL','FAILED')
AUDIT_KINDS=('FILE','CLAIM','FORMULA','FUNCTION','DATA','REQUIREMENT','VISUAL_CONTENT','VISUAL_LAYOUT','OTHER')
FORMATS={'json':('.json',),'text':(), 'csv':('.csv',),'zip':('.zip',),'manifest_zip':('.zip',),'pdf':('.pdf',),'docx':('.docx',),'xlsx':('.xlsx',),'pptx':('.pptx',),'file':()}
CHECK_KINDS=('AUTOMATED','MODEL_REVIEW','HUMAN_REVIEW')
ID=re.compile(r'[A-Za-z0-9_-]{1,48}\Z')
HEX=re.compile(r'[0-9a-f]{64}\Z')

def req(ok,msg): c.require(ok,msg)
def obj(x,keys): req(isinstance(x,dict) and set(x)==set(keys),'invalid fields: expected '+', '.join(keys))
def arr(x): req(isinstance(x,list),'expected list'); return x
def ids(rows):
    out={}
    for r in arr(rows):
        req(isinstance(r,dict) and isinstance(r.get('id'),str) and ID.fullmatch(r['id']),'invalid record ID')
        req(r['id'] not in out,'duplicate record ID: '+r['id']);out[r['id']]=r
    return out

def strings(x): req(isinstance(x,list) and all(c.text(v) for v in x) and len(set(x))==len(x),'expected unique nonempty strings')
def path(x): c.relpath(x)
def nonempty(x): req(c.text(x),'nonempty text required')
def refs(x,allowed): strings(x);req(set(x)<=set(allowed),'unknown reference')

def validate_contract(s,p):
    obj(p,('context_note','history_scope','release_version','audit_mode','checks','outputs','units','dependencies','exclusions','identity','research_sources','research_required','build_required','visual_required','repair_limit','attempt_limit'))
    for k in ('context_note','history_scope','release_version'): nonempty(p[k])
    req(p['audit_mode'] in ('FULL','INCREMENTAL'),'invalid audit mode')
    for k in ('research_required','build_required','visual_required'):req(type(p[k]) is bool,'invalid applicability')
    req(type(p['repair_limit']) is int and 0<=p['repair_limit']<=s['repair_limit'],'invalid repair budget')
    req(type(p['attempt_limit']) is int and 1<=p['attempt_limit']<=5,'invalid check attempt budget')
    specs=ids(p['checks']);req(specs,'no check contracts')
    requirements={x['id'] for x in s['requirements'] if x['coverage']!='OUT_OF_SCOPE'};tasks={x['id'] for x in s['tasks'] if x['required']}
    for x in specs.values():
        obj(x,('id','kind','command','expected','gates','requirements','tasks','required'))
        req(x['kind'] in CHECK_KINDS and type(x['required']) is bool,'invalid check specification')
        req(isinstance(x['command'],list) and all(c.text(y) for y in x['command']),'invalid argv')
        req(bool(x['command'])==(x['kind']=='AUTOMATED'),'manual review must have empty argv; automated check needs argv')
        nonempty(x['expected']);refs(x['gates'],c.GATES);refs(x['requirements'],requirements);refs(x['tasks'],tasks)
    mandatory=[x for x in specs.values() if x['required']]
    req(requirements and requirements<=set(y for x in mandatory for y in x['requirements']),'unmapped applicable requirement')
    req(tasks<=set(y for x in mandatory for y in x['tasks']),'unmapped required task')
    required_gates={k for k,g in s['gates'].items() if g['required']}|{'requirements','integrity','delivery'}
    req(required_gates<=set(y for x in mandatory for y in x['gates']),'unmapped required quality gate')
    if p['build_required']:req(any('build' in x['gates'] for x in mandatory),'build check required')
    if p['research_required']:req(p['research_sources'] and any('sources' in x['gates'] for x in mandatory),'research source and check required')
    strings(p['research_sources'])
    outs={}
    for x in arr(p['outputs']):
        obj(x,('path','format','members'));path(x['path']);req(x['path'] not in outs,'duplicate output');outs[x['path']]=x
        req(x['format'] in FORMATS,'unsupported output format');req(not FORMATS[x['format']] or Path(x['path']).suffix.lower() in FORMATS[x['format']],'wrong output extension')
        req(isinstance(x['members'],dict),'members must map archive entry to candidate file')
        req(not x['members'] or x['format'] in ('zip','manifest_zip'),'archive member map only for ZIP')
        for name,src in x['members'].items():path(name);path(src);req(src!=x['path'],'archive cannot reference itself')
    req(outs and set(outs)=={x['path'] for x in s['deliverables'] if x['required']},'contract outputs must match required deliverables')
    units=ids(p['units']);req(units,'audit units missing')
    for u in units.values():
        obj(u,('id','path','locator','kind','checks','required','deleted'));path(u['path']);nonempty(u['locator']);req(u['kind'] in AUDIT_KINDS,'invalid audit kind');refs(u['checks'],specs)
        req(type(u['required']) is bool and type(u['deleted']) is bool,'invalid audit flags');req(u['checks'],'audit unit needs check method')
        if u['required']:req(all(specs[i]['required'] for i in u['checks']),'required audit uses optional check')
    if p['visual_required']:
        req({'VISUAL_CONTENT','VISUAL_LAYOUT'}<={u['kind'] for u in units.values() if u['required']},'visual content and layout must be audited separately')
    strings(p['dependencies']);[path(x) for x in p['dependencies']]
    req(isinstance(p['exclusions'],dict),'exclusions must map paths to reasons')
    for k,v in p['exclusions'].items():path(k);nonempty(v)
    for x in arr(p['identity']):obj(x,('path','pointer','expected'));path(x['path']);req(isinstance(x['pointer'],str) and (x['pointer']=='' or x['pointer'].startswith('/')),'invalid identity pointer')
    return p

def validate(s):
    e=s['execution'];obj(e,('contract','events','warnings'));validate_contract(s,e['contract'])
    ev=arr(e['events']);req(len(ev)>=4,'missing initial workflow history')
    phase=None; repairs=0
    for i,x in enumerate(ev):
        obj(x,('stage','date','fingerprint','reason'));nonempty(x['date']);nonempty(x['reason']);req(isinstance(x['fingerprint'],str) and HEX.fullmatch(x['fingerprint']),'invalid event fingerprint')
        st=x['stage']
        if i<4:req(st==STEPS[i],'invalid initial stages')
        elif st=='REPAIR_REQUIRED':req(phase not in ('STATE_COMMITTED','REPAIR_REQUIRED'),'invalid repair');repairs+=1
        elif phase=='REPAIR_REQUIRED':req(st=='PLANNED','repair must return to planned')
        elif st in INTERRUPTS:req(phase not in INTERRUPTS and phase!='STATE_COMMITTED','invalid interruption')
        elif phase in INTERRUPTS:
            req(st==next(z['stage'] for z in reversed(ev[:i-1]) if z['stage'] not in INTERRUPTS),'resume must return to prior stage')
        else:req(phase in STEPS and STEPS.index(phase)+1<len(STEPS) and st==STEPS[STEPS.index(phase)+1],'invalid workflow transition')
        phase=st
    req(repairs<=e['contract']['repair_limit'],'repair budget exceeded')
    seen={}
    for w in arr(e['warnings']):
        obj(w,('id','severity','location','message','action','reason','check'));req(isinstance(w['id'],str) and ID.fullmatch(w['id']),'invalid warning id')
        req(w['severity'] in ('CRITICAL','CORRECTNESS','PERFORMANCE','QUALITY','REVIEW'),'invalid warning severity')
        for k in ('location','message','reason'):nonempty(w[k])
        req(w['action'] in ('OPEN','ACCEPTED','FIXED'),'invalid warning action')
        if w['id'] not in seen:req(w['action']=='OPEN' and w['check']=='','warning must open first')
        else:
            old=seen[w['id']];req(old['action']=='OPEN' and all(old[k]==w[k] for k in ('severity','location','message')) and w['action']!='OPEN','warning identity or lifecycle invalid')
            if w['action']=='ACCEPTED':req(w['severity'] not in ('CRITICAL','CORRECTNESS','REVIEW') and w['check']=='','cannot accept critical, correctness or unreviewed warning')
            else:req(w['check'] in ids(e['contract']['checks']),'fixed warning requires declared check')
        seen[w['id']]=w
    return e

def update_guard(old,new,internal=False):
    a=old.get('execution');b=new.get('execution')
    if not a and not b:return
    req(b is not None,'execution contract cannot disappear')
    if not a:req(internal and old['phase']=='PLANNED','attach via guarded workflow only');return
    req(a['contract']==b['contract'],'execution contract is immutable; start a new authorized cycle')
    req(old['profile']==new['profile'],'project profile is locked; start a new authorized cycle for changed preferences')
    for key in ('decisions','lessons'):req(new[key][:len(old[key])]==old[key],key+' history is append-only')
    req(b['events'][:len(a['events'])]==a['events'],'workflow history is append-only')
    req(b['warnings'][:len(a['warnings'])]==a['warnings'],'warning history is append-only')
    repair=internal and any(x['stage']=='REPAIR_REQUIRED' for x in b['events'][len(a['events']):])
    if not repair:req(all(old['gates'][k]['status']!='FAIL' or new['gates'][k]['status']=='FAIL' for k in c.GATES),'failed gate cannot be cleared without repair')
    if not internal:req(a['events']==b['events'] and old['phase']==new['phase'],'use guarded advance/repair for transitions')

def event(s,stage,fp,reason):s['execution']['events'].append(dict(stage=stage,date=c.now(),fingerprint=fp,reason=reason))
def stage(s):return s['execution']['events'][-1]['stage']
def fetch(store):return c.validate(c.load(Path(store)/'PROJECT_STATE.json'))
def roots(store,baseline,candidate,records):
    dirs=[c.rootdir(p) for p in (store,baseline,candidate,records)]
    from itertools import combinations
    for a,b in combinations(dirs,2):c.separate(a,b)
    return dirs

def check_map(s,records,fp):
    valid,issues=c.check_records(s,records,fp); result={}
    for x in s['execution']['contract']['checks']:
        matches=[r for r in s['checks'] if re.fullmatch(re.escape(x['id'])+r'--[0-9]{3}',r['id']) and r['kind']==x['kind'] and r['command']==x['command'] and (x['kind']=='AUTOMATED' or r['expected']==x['expected']) and r['candidate_fingerprint']==fp]
        good=[]
        for r in matches:
            if not valid.get(r['id'],False):continue
            if r['kind']=='AUTOMATED':
                try:req(c.load(c.safe(c.rootdir(records),r['log_path'])).get('id')==r['id'],'check identity missing')
                except (ValueError,OSError,KeyError,TypeError):continue
            good.append(r['id'])
        bad=[r['id'] for r in matches if r['status']=='FAIL']
        st='FAIL' if bad else 'PASS' if good else 'NOT_AVAILABLE' if any(r['status']=='NOT_AVAILABLE' for r in matches) else 'PARTIAL' if matches else 'NOT_RUN'
        result[x['id']]={'status':st,'check_ids':good,'observations':[r['id'] for r in matches]}
    return result

def synchronize(s,m):
    specs=s['execution']['contract']['checks']
    def linked(field,id):return [x for x in specs if id in x[field] and x['required']]
    def records(xs):return sorted({i for x in xs for i in m[x['id']]['check_ids']})
    def passed(xs):return bool(xs) and all(m[x['id']]['status']=='PASS' for x in xs)
    for k,g in s['gates'].items():
        xs=linked('gates',k)
        if xs and g['status']!='FAIL':g.update(status='PASS' if passed(xs) else 'FAIL' if any(m[x['id']]['status']=='FAIL' for x in xs) else 'PARTIAL',check_ids=records(xs),reason='guarded contract observations (scope defined by check specifications)')
    for q in s['requirements']:
        xs=linked('requirements',q['id'])
        if xs:q.update(coverage='DIRECT' if passed(xs) else 'NEEDS_REVIEW',check_ids=records(xs))
    for t in s['tasks']:
        if t['required']:t['status']='PENDING'
    for t in s['tasks']:
        if t['status']=='DONE' and any(d not in {x['id'] for x in s['tasks'] if x['status']=='DONE'} for d in t['depends_on']):t['status']='PENDING'
    for _ in s['tasks']:
        done={t['id'] for t in s['tasks'] if t['status']=='DONE'}
        for t in s['tasks']:
            xs=linked('tasks',t['id'])
            if passed(xs) and set(t['depends_on'])<=done:t['status']='DONE'

def output_health(root,x):
    try:
        p=c.safe(root,x['path']);r=c.file_record(p);req(r['bytes']>0,'empty file');fmt=x['format']
        if fmt=='json':c.load(p)
        elif fmt=='text':p.read_text(encoding='utf-8-sig')
        elif fmt=='csv':req(c.domain_check(root,'csv_shape',x['path'])['status']=='PASS','invalid CSV')
        elif fmt=='pdf':
            if not shutil.which('pdfinfo'):return {'path':x['path'],'status':'NOT_AVAILABLE','reason':'pdfinfo unavailable'}
            proc=subprocess.run(['pdfinfo',str(p)],capture_output=True,timeout=15);req(proc.returncode==0 and re.search(rb'^Pages:\s+[1-9][0-9]*',proc.stdout,re.M),'unreadable PDF or no pages')
        elif fmt in ('zip','manifest_zip','docx','xlsx','pptx'):
            if fmt=='manifest_zip':c.verify_package(p)
            with zipfile.ZipFile(p) as z:
                entries=z.infolist();names=[i.filename for i in entries];req(len(names)<=c.MAX_FILES+1 and sum(i.file_size for i in entries)<=c.MAX_TOTAL,'archive exceeds budget')
                files=[i for i in entries if not i.is_dir()];dirs=[i.filename[:-1] for i in entries if i.is_dir()];c.portable_members([i.filename for i in files],dirs);req(len(set(names))==len(names),'duplicate archive entry')
                for i in entries:
                    path(i.filename[:-1] if i.is_dir() else i.filename);kind=stat.S_IFMT(i.external_attr>>16);req(kind in (0,stat.S_IFDIR if i.is_dir() else stat.S_IFREG) and i.file_size<=c.MAX_FILE and (not i.is_dir() or i.file_size==0),'unsafe archive entry')
                req(z.testzip() is None,'archive CRC failed')
                if fmt in ('docx','xlsx','pptx'):
                    needed={'docx':'word/document.xml','xlsx':'xl/workbook.xml','pptx':'ppt/presentation.xml'}[fmt];req({'[Content_Types].xml',needed}<=set(names),'wrong Office package')
                for member,src in x['members'].items():req(c.file_record(c.safe(root,src))['sha256']==hashlib.sha256(z.read(member)).hexdigest(),'archive/source mismatch: '+member)
        return {'path':x['path'],'status':'PASS','format':fmt,**r,'scope':'format/readability only'}
    except (ValueError,OSError,KeyError,UnicodeError,zipfile.BadZipFile,RuntimeError,subprocess.TimeoutExpired) as e:return {'path':x['path'],'status':'FAIL','reason':str(e)}

def scope_issues(s,baseline,candidate,root=None):
    if c.state_snapshot(s,baseline)['fingerprint']!=s['baseline']['fingerprint']:return ['baseline changed']
    d=c.diff(s['baseline'],candidate);a=s['scope']
    issues=[f'unauthorized {k}: {p}' for k,ps in d.items() for p in ps if a['mode']!='edit' or not c.in_scope(p,a['allowed']) or c.in_scope(p,a['protected']) or (k=='deleted' and not c.in_scope(p,a['deletable']))]
    if root is not None and not c.include_modes(s):
        for name in set(s['baseline']['files'])&set(candidate['files']):
            if a['mode']!='edit' or not c.in_scope(name,a['allowed']) or c.in_scope(name,a['protected']):
                if stat.S_IMODE(c.safe(c.rootdir(baseline),name).stat().st_mode)!=stat.S_IMODE(c.safe(c.rootdir(root),name).stat().st_mode):issues.append('unauthorized mode change: '+name)
    return issues

def assessment(s,baseline,root,records,cand=None,enforce_stage=True):
    p=s['execution']['contract'];cand=cand or c.state_snapshot(s,root);fp=cand['fingerprint'];m=check_map(s,records,fp);blocks=[];warn=[]
    for x in p['checks']:
        if m[x['id']]['status']!='PASS':(blocks if x['required'] or m[x['id']]['status']=='FAIL' else warn).append('check '+x['id']+': '+m[x['id']]['status'])
    health=[output_health(root,x) for x in p['outputs']];blocks.extend('output '+x['path']+': '+x['status'] for x in health if x['status']!='PASS')
    drift=[]
    for x in p['identity']:
        try:req(c.canonical(c.pointer(c.load(c.safe(root,x['path'])),x['pointer']))==c.canonical(x['expected']),'identity differs')
        except (ValueError,KeyError,OSError,IndexError,TypeError) as e:drift.append({'path':x['path'],'pointer':x['pointer'],'reason':str(e)})
    blocks.extend('context drift: '+x['path']+x['pointer'] for x in drift)
    diff=c.diff(s['baseline'],cand);target=set(p['dependencies'])|set(y for xs in diff.values() for y in xs)
    if p['audit_mode']=='FULL':target|=set(cand['files'])
    units=[];verified_paths=set();declared_paths=set();valid,_=c.check_records(s,records,fp)
    for u in p['units']:
        declared_paths.add(u['path']);statuses=[m[i]['status'] for i in u['checks']];exists=u['path'] in cand['files'];presence=(not exists and u['path'] in diff['deleted']) if u['deleted'] else exists
        st='DEFECT_FOUND' if not presence or 'FAIL' in statuses else 'VERIFIED' if all(x=='PASS' for x in statuses) else 'PARTIALLY_VERIFIED' if 'PASS' in statuses else 'BLOCKED' if 'NOT_AVAILABLE' in statuses else 'UNVERIFIED'
        bugs=[x for x in s['bugs'] if x['location']==u['path'] or x['location'].startswith(u['path']+':')]
        if bugs:
            if any(x['status']!='FIXED' for x in bugs):st='DEFECT_FOUND'
            elif st=='VERIFIED' and all(x['check_ids'] and all(valid.get(i,False) for i in x['check_ids']) for x in bugs):st='FIXED_VERIFIED'
            elif st!='DEFECT_FOUND':st='FIXED_PENDING_REVIEW'
        units.append({**u,'status':st,'fingerprint':fp,'artifact':cand['files'].get(u['path']),'bug_ids':[x['id'] for x in bugs],'observations':sorted({j for i in u['checks'] for j in m[i]['observations']})})
        if st not in ('VERIFIED','FIXED_VERIFIED') and u['required']:blocks.append('audit unit '+u['id']+': '+st)
        elif st not in ('VERIFIED','FIXED_VERIFIED'):warn.append('optional audit '+u['id']+': '+st)
    for path_ in declared_paths:
        if all(u['status'] in ('VERIFIED','FIXED_VERIFIED') for u in units if u['path']==path_):verified_paths.add(path_)
    uncovered=sorted(target-verified_paths-set(p['exclusions']));excluded=sorted(target&set(p['exclusions']));blocks.extend('uncovered audit path: '+x for x in uncovered)
    if excluded:warn.append('explicit audit exclusions: '+', '.join(excluded))
    for u in units:
        if u['path'] in p['exclusions'] and u['required']:blocks.append('required audit cannot be excluded: '+u['id'])
    ev={x['id']:x for x in s['evidence']}
    for i in p['research_sources']:
        x=ev.get(i,{}); 
        if x.get('access') not in ('FULL_TEXT_REVIEWED','SECTION_REVIEWED','USER_FILE_REVIEWED') or not c.text(x.get('locator')) or not c.text(x.get('finding')):blocks.append('source not actually recorded as read: '+i)
    warnings={x['id']:x for x in s['execution']['warnings']}
    for i,x in warnings.items():
        if x['action']=='FIXED' and m[x['check']]['status']=='PASS':continue
        if x['action']=='OPEN' or x['action']=='FIXED':blocks.append('unresolved warning '+i)
        else:warn.append('accepted warning '+i+': '+x['reason'])
    ready_stage=stage(s)=='PACKAGED' or (stage(s)=='STATE_COMMITTED' and s['phase']=='ACCEPTED' and any(v['id']==s['accepted_version'] and v['fingerprint']==fp for v in s['versions']))
    if enforce_stage:
        if not ready_stage:blocks.append('workflow not packaged or committed: '+stage(s))
        if s['execution']['events'][-1]['fingerprint']!=fp:blocks.append('candidate changed since workflow checkpoint')
    blocks+=scope_issues(s,baseline,cand,root)
    for name in set(s['baseline']['files'])&set(cand['files']):
        if c.in_scope(name,s['scope']['protected']) and (c.safe(c.rootdir(baseline),name).stat().st_mode&0o111)!=(c.safe(c.rootdir(root),name).stat().st_mode&0o111):blocks.append('protected executable mode changed: '+name)
    n=sum(u['status'] in ('VERIFIED','FIXED_VERIFIED') for u in units)
    learning=[{'id':x['id'],'category':x['category'],'regression':x['regression'],'status':'CHECK_PASSED' if x['regression'] in m and m[x['regression']]['status']=='PASS' else 'UNVALIDATED_LESSON','scope':'recorded regression observation, not proof of generalization'} for x in s['lessons']]
    return {'status':'FAIL' if blocks else 'PARTIAL' if warn else 'PASS','blockers':blocks,'warnings':warn,'checks':m,'outputs':health,'identity_drift':drift,'lessons':learning,'audit':{'mode':p['audit_mode'],'units':units,'verified':n,'declared':len(units),'ratio':n/len(units),'target_paths':len(target),'verified_target_paths':len(target&verified_paths),'excluded_paths':excluded,'uncovered_paths':uncovered,'limitations':'declared units only; file coverage does not prove complete semantic coverage'},'extra_gates':{'file_health':'PASS' if all(x['status']=='PASS' for x in health) else 'FAIL','state':'PASS' if not enforce_stage or (ready_stage and s['execution']['events'][-1]['fingerprint']==fp) else 'FAIL'}}

def attach(store,baseline,candidate,records,contract,expected):
    st,b,w,r=roots(store,baseline,candidate,records);s=fetch(st);req(s['revision']==expected and s['phase']=='PLANNED' and 'execution' not in s,'expected new planned ledger')
    snap=c.state_snapshot(s,b);req(snap['fingerprint']==s['baseline']['fingerprint'],'baseline mismatch');req(c.state_snapshot(s,w)['fingerprint']==snap['fingerprint'],'attach before editing candidate');req(c.snapshot(b)['fingerprint']==c.snapshot(w)['fingerprint'],'attach before editing candidate mode')
    validate_contract(s,contract);req(contract['release_version'] not in {x['id'] for x in s['versions']},'release version already exists');s['execution']={'contract':contract,'events':[],'warnings':[]}
    for name in STEPS[:4]:event(s,name,snap['fingerprint'],{'RECEIVED':'request stored in ledger','CONTEXT_RESOLVED':contract['context_note'],'BASELINE_VERIFIED':'baseline and candidate hashes match','PLANNED':'contract locked'}[name])
    s['phase']='BUILDING';return c.commit(st,s,expected,execution_internal=True)

def run(store,baseline,candidate,records,spec_id,argv,expected,timeout=30):
    st,b,w,r=roots(store,baseline,candidate,records);s=fetch(st);req(s['revision']==expected and stage(s) in ('PLANNED','RESEARCHED','IMPLEMENTED','BUILT'),'check not allowed in current stage')
    spec=ids(s['execution']['contract']['checks'])[spec_id];req(spec['kind']=='AUTOMATED' and argv==spec['command'],'explicit trusted argv must match locked contract')
    req(not scope_issues(s,b,c.state_snapshot(s,w),w),'scope violation before check')
    prior=[x for x in s['checks'] if re.fullmatch(re.escape(spec_id)+r'--[0-9]{3}',x['id'])];req(len(prior)<s['execution']['contract']['attempt_limit'],'attempt limit reached; record blocker')
    record=c.run_check(w,r,spec_id+'--'+f'{len(prior)+1:03d}',argv,timeout,include_modes=c.include_modes(s));s['checks'].append(record)
    # No automatic retry: preserve actual failure, let host select a permitted repair or fallback.
    s=c.commit(st,s,expected);return {'state_revision':s['revision'],'check':record,'recovery':'repair candidate or record blocker; no automatic retry' if record['status']!='PASS' else 'continue next applicable step'}

def advance(store,baseline,candidate,records,expected,reason='observed stage checks'):
    st,b,w,r=roots(store,baseline,candidate,records);s=fetch(st);req(s['revision']==expected,'stale revision');old=stage(s);req(old in STEPS and old not in ('PACKAGED','STATE_COMMITTED'),'stage cannot advance');new=STEPS[STEPS.index(old)+1]
    snap=c.state_snapshot(s,w);fp=snap['fingerprint'];p=s['execution']['contract'];req(not scope_issues(s,b,snap,w),'scope violation');m=check_map(s,r,fp)
    if new=='RESEARCHED':
        if p['research_required']:
            ev={x['id']:x for x in s['evidence']};req(all(i in ev and ev[i]['access'] in ('FULL_TEXT_REVIEWED','SECTION_REVIEWED','USER_FILE_REVIEWED') for i in p['research_sources']),'required sources not read')
        else:reason='NOT_APPLICABLE: research not required by contract'
    elif new=='BUILT':
        if p['build_required']:req(all(m[x['id']]['status']=='PASS' for x in p['checks'] if x['required'] and 'build' in x['gates']),'required build observations missing')
        else:reason='NOT_APPLICABLE: separate build not required'
    elif new=='VALIDATED':
        synchronize(s,m);report=assessment(s,b,w,r,snap,False);req(not report['blockers'],'validation blocked: '+ '; '.join(report['blockers']));s['phase']='REVIEWING'
    elif new=='REVIEWED':
        report=c.review(s,b,w,r,enforce_execution_stage=False);req(report['verdict']!='REJECTED','review rejected: '+str(report['blocking_gates'])+' '+str(report.get('execution',{}).get('blockers',[])))
    elif new=='PACKAGED':
        req(s['execution']['events'][-1]['fingerprint']==fp,'candidate changed after review; repair/revalidate');report=assessment(s,b,w,r,snap,False);req(not report['blockers'],'delivery blocked: '+ '; '.join(report['blockers']))
    if old in ('VALIDATED','REVIEWED'):req(s['execution']['events'][-1]['fingerprint']==fp,'candidate changed after validation; repair/revalidate')
    event(s,new,fp,reason);return c.commit(st,s,expected,execution_internal=True)

def interrupt(store,baseline,candidate,records,expected,kind,reason):
    st,b,w,r=roots(store,baseline,candidate,records);s=fetch(st);req(s['revision']==expected,'stale revision');nonempty(reason);fp=c.state_snapshot(s,w)['fingerprint'];old=stage(s)
    if kind=='RESUME':
        req(old in INTERRUPTS,'not interrupted');req(fp==s['execution']['events'][-1]['fingerprint'],'candidate changed while interrupted; use repair');kind=s['execution']['events'][-2]['stage']
    elif kind=='REPAIR':
        req(old!='STATE_COMMITTED','accepted state frozen');event(s,'REPAIR_REQUIRED',fp,reason);kind='PLANNED'
        if s['phase']=='REVIEWING':s['phase']='BUILDING';s['repair_round']+=1
        for gate in s['gates'].values():
            if gate['status']=='FAIL':gate.update(status='NOT_RUN',reason='explicit repair started; prior revision preserved',check_ids=[])
    else:req(kind in INTERRUPTS,'unknown interruption')
    event(s,kind,fp,reason);return c.commit(st,s,expected,execution_internal=True)

def handoff(store,baseline,candidate,records,output):
    st,b,w,r=roots(store,baseline,candidate,records);s=fetch(st);req(s['phase']=='ACCEPTED' and stage(s)=='STATE_COMMITTED','no committed accepted state')
    v=next(x for x in s['versions'] if x['id']==s['accepted_version']);req(c.state_snapshot(s,w)['fingerprint']==v['fingerprint'],'accepted candidate no longer matches');rp=c.safe(st,v['report_path']);req(c.file_record(rp)['sha256']==v['report_sha256'],'review report changed')
    review=c.review(s,b,w,r,enforce_execution_stage=False);req(review['verdict']!='REJECTED','handoff review rejected');a=review['execution'];req(not a['blockers'],'handoff blocked: '+str(a['blockers']))
    p=Path(output);req(all(not p.resolve().is_relative_to(x) for x in (b,w,r,st)),'receipt must be separate from project/state')
    receipt={'status':'READY_FOR_HANDOFF','version':v['id'],'verdict':review['verdict'],'accepted_verdict':v['verdict'],'state_sha256':c.file_record(st/'PROJECT_STATE.json')['sha256'],'review_sha256':v['report_sha256'],'outputs':a['outputs'],'note':'Local paths and bytes verified; host must attach actual artifacts. No claim of external delivery or account installation.'};c.fresh(p,c.json_bytes(receipt));return receipt

def complete(store,baseline,candidate,records,expected,authorized_commands,receipt,timeout=30):
    """Drive applicable deterministic stages after host planning, research and edits.
    No command is executed solely because it appeared in an imported contract.
    """
    st,b,w,r=roots(store,baseline,candidate,records);s=fetch(st);req(s['revision']==expected,'stale revision')
    specs=ids(s['execution']['contract']['checks']);req(isinstance(authorized_commands,dict),'explicit approved argv map required')
    for key,argv in authorized_commands.items():req(key in specs and specs[key]['kind']=='AUTOMATED' and argv==specs[key]['command'],'approved argv differs from locked specification')
    p=Path(receipt);req(p.parent.is_dir() and not os.path.lexists(p) and all(not p.resolve().is_relative_to(x) for x in (st,b,w,r)),'receipt destination must be fresh and separate')
    observed=[]
    if stage(s) in INTERRUPTS:return {'status':stage(s),'revision':s['revision'],'observed':observed,'reason':'explicit resume or repair required'}
    try:
        for _ in range(len(STEPS)+1):
            s=fetch(st);current=stage(s)
            if current=='STATE_COMMITTED':return {'status':'READY_FOR_HANDOFF','revision':s['revision'],'observed':observed,'receipt':handoff(st,b,w,r,p)}
            if current=='PACKAGED':
                c.finalize(st,b,w,r,s['revision'],s['execution']['contract']['release_version']);continue
            if current in ('IMPLEMENTED','BUILT'):
                for key,x in specs.items():
                    s=fetch(st);m=check_map(s,r,c.state_snapshot(s,w)['fingerprint']);status=m[key]['status']
                    if status=='PASS':continue
                    if status=='FAIL':raise ValueError('failed current check requires repair: '+key)
                    if key not in authorized_commands:
                        if x['required']:raise ValueError('required check needs explicit trusted execution or specialist observation: '+key)
                        continue
                    result=run(st,b,w,r,key,authorized_commands[key],s['revision'],timeout);observed.append(result['check'])
                    if result['check']['status']!='PASS' and x['required']:raise ValueError('required check did not pass: '+key+' '+result['check']['status'])
            s=fetch(st);advance(st,b,w,r,s['revision'])
        raise ValueError('workflow step budget exhausted')
    except (ValueError,OSError,KeyError,TypeError,RuntimeError) as e:
        s=fetch(st)
        if stage(s) not in INTERRUPTS and stage(s)!='STATE_COMMITTED':
            kind='FAILED' if any(x['status']=='FAIL' for x in observed) else 'BLOCKED'
            s=interrupt(st,b,w,r,s['revision'],kind,str(e))
        return {'status':stage(s) if stage(s) in INTERRUPTS else 'PARTIAL','revision':s['revision'],'observed':observed,'reason':str(e)}

def extract_verified(archive,destination):
    src=Path(archive);req(src.is_file() and not src.is_symlink(),'invalid archive source');before=c.file_record(src)
    result=c.verify_package(src);dst=Path(destination);req(dst.parent.is_dir() and not dst.parent.is_symlink(),'destination parent unavailable');dst.mkdir(mode=0o700)
    try:
        with zipfile.ZipFile(src) as z:
            manifest=json.loads(z.read('ARTIFACT_MANIFEST.json'),object_pairs_hook=c.no_duplicates)
            req(manifest['fingerprint']==result['fingerprint'] and set(z.namelist())==set(manifest['files'])|{'ARTIFACT_MANIFEST.json'},'archive changed after validation')
            for name,rec in manifest['files'].items():
                c.relpath(name);p=dst/name;p.parent.mkdir(parents=True,exist_ok=True);data=z.read(name)
                req(len(data)==rec['bytes'] and hashlib.sha256(data).hexdigest()==rec['sha256'],'archive member changed')
                c.fresh(p,data);p.chmod(rec.get('mode',0o644))
            c.fresh(dst/'ARTIFACT_MANIFEST.json',c.json_bytes(manifest))
        req(c.file_record(src)==before,'archive changed during extraction')
    except BaseException:
        shutil.rmtree(dst);raise
    return {'status':'PASS','files':result['files'],'fingerprint':result['fingerprint'],'scope':'verified fresh extraction with modes; no skill registration, installation or test execution'}

ALIASES={'بررسی و باگ گیری کن':'repair','بررسی و باگگیری کن':'repair','ادامه بده':'continue','continue':'continue','apply':'apply','اعمال کن':'apply','بررسی کن':'inspect','review':'inspect','inspect':'inspect','باگ گیری کن':'repair','باگگیری کن':'repair','debug':'repair','fix bugs':'repair','فایل ها را بده':'deliver','deliver files':'deliver','نسخه نهایی بده':'deliver','final version':'deliver','بیشتر پیدا کن':'research','find more':'research'}
def repeated(turns):
    req(isinstance(turns,list),'history must be array');groups={};unclassified=[];seen=set()
    for t in turns:
        obj(t,('id','goal_id','target','text','intent','relation'));req(t['id'] not in seen,'duplicate history turn');seen.add(t['id'])
        for k in ('id','goal_id','target','text'):nonempty(t[k])
        req(t['relation'] in ('SAME_REQUEST','NEW_PREFERENCE','NEW_REQUEST','UNKNOWN'),'invalid history relation')
        norm=' '.join(unicodedata.normalize('NFKC',t['text']).casefold().replace('ي','ی').replace('ك','ک').replace('\u200c',' ').replace('-',' ').strip(' !؟?،؛.').split())
        intent=t['intent'] or ALIASES.get(norm)
        if not intent or not isinstance(intent,str) or t['relation']!='SAME_REQUEST':unclassified.append(t['id']);continue
        key=(t['goal_id'],t['target'],intent);groups.setdefault(key,[]).append(t['id'])
    return {'repeated':[{'goal_id':k[0],'target':k[1],'intent':k[2],'turn_ids':v,'count':len(v),'decision':'REVIEW_WORKFLOW_GAP_NOT_PERMISSION'} for k,v in groups.items() if len(v)>1],'unclassified_or_new':unclassified,'observed_turns':len(turns),'scope':'provided user-turn annotations only; lexical aliases are not semantic understanding or proof of defect'}

def assess(store,baseline,candidate,records):
    st,b,w,r=roots(store,baseline,candidate,records);s=fetch(st)
    req('execution' in s,'no attached execution contract; use project_core review for legacy state')
    review=c.review(s,b,w,r)
    result=review['execution']
    result['review_verdict']=review['verdict']
    result['core_blockers']={key:review[key] for key in ('blocking_gates','unresolved_high_bugs','unresolved_important_claims','current_failed_checks','pending_required_tasks','missing_deliverables','violations')}
    if review['verdict']=='REJECTED':result['status']='FAIL'
    elif review['verdict']=='ACCEPTED_WITH_WARNINGS':result['status']='PARTIAL'
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='op',required=True)
    for op in ('attach','run','advance','interrupt','assess','handoff','complete'):
        q=sub.add_parser(op);q.add_argument('store');q.add_argument('--baseline',required=True);q.add_argument('--candidate',required=True);q.add_argument('--records',required=True)
        if op not in ('assess','handoff'):q.add_argument('--expected',required=True,type=int)
        if op=='attach':q.add_argument('--contract',required=True)
        if op=='run':q.add_argument('--spec',required=True);q.add_argument('--trusted-command',required=True);q.add_argument('--timeout',type=int,default=30)
        if op=='interrupt':q.add_argument('--kind',choices=INTERRUPTS+('RESUME','REPAIR'),required=True);q.add_argument('--reason',required=True)
        if op=='handoff':q.add_argument('--output',required=True)
        if op=='complete':q.add_argument('--approved-commands',required=True,help='JSON file mapping explicitly authorized spec IDs to exact argv');q.add_argument('--output',required=True);q.add_argument('--timeout',type=int,default=30)
    q=sub.add_parser('repeated');q.add_argument('history');q=sub.add_parser('extract');q.add_argument('archive');q.add_argument('destination');a=p.parse_args()
    try:
        if a.op=='repeated':result=repeated(c.load(a.history))
        elif a.op=='extract':result=extract_verified(a.archive,a.destination)
        else:
            args=(a.store,a.baseline,a.candidate,a.records)
            if a.op=='attach':result=attach(*args,c.load(a.contract),a.expected)
            elif a.op=='run':result=run(*args,a.spec,json.loads(a.trusted_command),a.expected,a.timeout)
            elif a.op=='advance':result=advance(*args,a.expected)
            elif a.op=='interrupt':result=interrupt(*args,a.expected,a.kind,a.reason)
            elif a.op=='handoff':result=handoff(*args,a.output)
            elif a.op=='complete':result=complete(*args,a.expected,c.load(a.approved_commands),a.output,a.timeout)
            else:
                result=assess(*args)
        print(c.json_bytes(result).decode(),end='');return 1 if result.get('status') in ('FAIL','FAILED','BLOCKED','PARTIAL') or result.get('check',{}).get('status') not in (None,'PASS') else 0
    except (ValueError,KeyError,TypeError,IndexError,OSError,RuntimeError,zipfile.BadZipFile) as e:print(json.dumps({'status':'ERROR','reason':str(e)},ensure_ascii=False),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
