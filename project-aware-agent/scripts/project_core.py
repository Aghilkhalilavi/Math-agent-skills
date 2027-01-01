#!/usr/bin/env python3
"""Portable project ledger and deterministic checks; not an autonomous model or sandbox."""
from __future__ import annotations
import argparse, ast, csv, difflib, hashlib, io, json, os, re, shutil, stat, subprocess, sys, tempfile, time, unicodedata, zipfile
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path, PurePosixPath
from itertools import combinations

VERSION='2.5.0'
GATES=('requirements','domain','logic','sources','integrity','build','visual','consistency','security','reproducibility','regression','delivery')
STATUSES=('PASS','FAIL','PARTIAL','NOT_RUN','NOT_AVAILABLE','NOT_APPLICABLE')
DOMAINS=('general','mathematics','engineering','software','data','research','education','humanities','design','sensitive','latex')
ACCESS=('FULL_TEXT_REVIEWED','SECTION_REVIEWED','ABSTRACT_ONLY','METADATA_ONLY','ACCESS_FAILED','UNVERIFIED','USER_FILE_REVIEWED')
COVERAGE=('FULL','DIRECT','PARTIAL','INDIRECT','NONE','AMBIGUOUS','NEEDS_REVIEW','OUT_OF_SCOPE')
MAX_FILE=128*1024*1024
MAX_TOTAL=512*1024*1024
MAX_FILES=10000
SKIP={'.git','__pycache__','.pytest_cache','.mypy_cache'}
SCHEMA=Path(__file__).resolve().parents[1]/'schemas'/'project-state.schema.json'

def now(): return datetime.now(timezone.utc).isoformat()
def canonical(x): return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(x): return hashlib.sha256(canonical(x)).hexdigest()
def text(x): return isinstance(x,str) and bool(x.strip())
def require(ok,message):
    if not ok: raise ValueError(message)
def no_duplicates(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,f'duplicate JSON key: {k}'); result[k]=v
    return result

def load(path):
    path=Path(path); require(path.is_file() and not path.is_symlink() and path.stat().st_size<=16*1024*1024,f'invalid JSON file: {path}')
    return json.loads(path.read_text(encoding='utf-8-sig'),object_pairs_hook=no_duplicates,parse_constant=lambda v: (_ for _ in ()).throw(ValueError('nonfinite JSON value')))
def fresh(path, data):
    path=Path(path); require(path.parent.is_dir(),'output parent must exist')
    with path.open('xb') as f: f.write(data)
def json_bytes(obj): return (json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def rootdir(path):
    p=Path(path); require(not p.is_symlink() and p.is_dir(),f'expected directory: {p}'); return p.resolve(strict=True)
def relpath(s):
    require(isinstance(s,str) and s and '\\' not in s and '\x00' not in s and ':' not in s,'invalid relative path')
    p=PurePosixPath(s); require(not p.is_absolute() and p.as_posix()==s and all(x not in ('..','.') for x in p.parts) and s!='.','noncanonical/escaping path: '+s)
    return p

def safe(root,s):
    p=root
    for part in relpath(s).parts:
        p=p/part; require(not p.is_symlink(),'symlink rejected: '+s)
    require(p.is_file() and p.resolve().is_relative_to(root),'missing/nonregular file: '+s)
    return p

def file_record(p):
    before=p.stat(); require(before.st_size<=MAX_FILE,'file too large: '+str(p))
    h=hashlib.sha256(); n=0
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            n+=len(chunk); require(n<=MAX_FILE,'file too large'); h.update(chunk)
    after=p.stat(); require((before.st_size,before.st_mtime_ns,before.st_ino)==(after.st_size,after.st_mtime_ns,after.st_ino) and n==after.st_size,'file changed during hashing: '+str(p))
    return {'sha256':h.hexdigest(),'bytes':n}

def snapshot(root, include_modes=True):
    root=rootdir(root); files={}; skipped=[]; total=0
    def fail(e): raise e
    for d,dirs,names in os.walk(root,followlinks=False,onerror=fail):
        dirs.sort(); names.sort()
        for name in list(dirs):
            p=Path(d)/name; s=p.relative_to(root).as_posix()
            require(not p.is_symlink(),'symlink directory: '+s)
            if name in SKIP: dirs.remove(name); skipped.append(s)
        for name in names:
            p=Path(d)/name; s=p.relative_to(root).as_posix(); relpath(s)
            record=file_record(safe(root,s))
            if include_modes:record['mode']=stat.S_IMODE(p.stat().st_mode)
            total+=record['bytes']; files[s]=record
            require(len(files)<=MAX_FILES and total<=MAX_TOTAL,'snapshot budget exceeded; narrow explicit project root')
    return {'files':files,'excluded_cache_dirs':sorted(skipped),'fingerprint':digest(files)}

def include_modes(s):
    """Old schema-1 baselines contain byte records only. Preserve their fingerprints."""
    files=s['baseline']['files']
    return all('mode' in record for record in files.values()) if files else s['skill_version'] in ('2.1.1', '2.1.2', '2.2.0', '2.2.1', '2.3.0', '2.3.1', '2.3.2', '2.4.0', VERSION)

def state_snapshot(s,root):return snapshot(root,include_modes(s))

def content_snapshot(snap):
    files={p:{k:v for k,v in rec.items() if k!='mode'} for p,rec in snap['files'].items()}
    return {**snap,'files':files,'fingerprint':digest(files)}

def diff(a,b):
    x,y=a['files'],b['files']; return {'added':sorted(y.keys()-x.keys()),'deleted':sorted(x.keys()-y.keys()),'modified':sorted(k for k in x.keys()&y.keys() if x[k]!=y[k])}

def in_scope(path, patterns):
    return any(path==s or (s.endswith('/') and path.startswith(s)) for s in patterns)
def validate_scope(values):
    for s in values: relpath(s.rstrip('/')); require(not s.endswith('//'),'invalid prefix')
def separate(a,b): require(a!=b and not a.is_relative_to(b) and not b.is_relative_to(a),'roots must be separate, non-nested directories')

def validate(s):
    try: from jsonschema import Draft202012Validator
    except ImportError as e: raise ValueError('jsonschema dependency missing; validation NOT_AVAILABLE (no install attempted)') from e
    errors=list(Draft202012Validator(load(SCHEMA)).iter_errors(s)); require(not errors,'schema: '+'; '.join(f'{list(e.absolute_path)}: {e.message}' for e in errors[:5]))
    require(s['schema_version']==1,'unsupported schema version')
    for k in ('allowed','deletable','protected'): validate_scope(s['scope'][k])
    require(s['scope']['mode']=='edit' or not (s['scope']['allowed'] or s['scope']['deletable']),'read-only scope cannot authorize changes')
    for k in ('requirements','tasks','evidence','claims','checks','bugs','decisions','lessons','versions','consistency_rules'):
        ids=[r['id'] for r in s[k]]; require(len(set(ids))==len(ids),'duplicate id in '+k)
    index={k:{r['id']:r for r in s[k]} for k in ('requirements','tasks','evidence','claims','checks','bugs','versions')}
    def refs(ids,k): require(set(ids)<=index[k].keys(),'unknown '+k+' reference')
    for k in ('requirements','claims','bugs'):
        for r in s[k]: refs(r['evidence_ids'],'evidence'); refs(r['check_ids'],'checks')
    for r in s['requirements']:
        if r['coverage'] in ('FULL','DIRECT'): require(r['evidence_ids'] or r['check_ids'],'covered requirement lacks evidence/check')
    for r in s['claims']:
        if r['status']=='SUPPORTED':
            require(any(index['evidence'][i]['support']=='SUPPORTS' for i in r['evidence_ids']) or r['check_ids'],'supported claim lacks supporting evidence/check')
            if r['kind']=='content': require(any(index['evidence'][i]['access'] in ('FULL_TEXT_REVIEWED','SECTION_REVIEWED','USER_FILE_REVIEWED') and index['evidence'][i]['support']=='SUPPORTS' for i in r['evidence_ids']) or r['check_ids'],'content claim has only metadata/unreviewed evidence')
    for r in s['evidence']:
        if r['access'] in ('FULL_TEXT_REVIEWED','SECTION_REVIEWED','USER_FILE_REVIEWED'): require(text(r['locator']) and text(r['finding']),'reviewed source missing exact locator/finding')
        if r['support']=='SUPPORTS': require(r['access'] not in ('ACCESS_FAILED','UNVERIFIED'),'unavailable evidence cannot support claim')
    for r in s['tasks']: refs(r['depends_on'],'tasks'); refs(r['requirement_ids'],'requirements')
    visiting=set(); done=set()
    def visit(k):
        require(k not in visiting,'task dependency cycle')
        if k in done:return
        visiting.add(k)
        for dep in index['tasks'][k]['depends_on']: visit(dep)
        visiting.remove(k);done.add(k)
    for k in index['tasks']: visit(k)
    for r in s['tasks']:
        if r['status']=='DONE': require(all(index['tasks'][d]['status']=='DONE' for d in r['depends_on']),'done task has incomplete dependency')
    for k,g in s['gates'].items():
        refs(g['check_ids'],'checks'); refs(g['evidence_ids'],'evidence')
        if g['status']=='PASS': require(g['check_ids'] or g['evidence_ids'],'PASS gate has no supporting record: '+k)
        if not g['required']: require(text(g['reason']),'optional gate needs reason')
        if g['status']=='NOT_APPLICABLE': require(not g['required'] and text(g['reason']),'required gate cannot be N/A: '+k)
    for r in s['bugs']:
        if r['status']=='FIXED': require(text(r['root_cause']) and text(r['fix']) and r['check_ids'],'fixed bug requires RCA, fix, and regression check')
    for r in s['deliverables']: relpath(r['path'])
    require(len({x['path'] for x in s['deliverables']})==len(s['deliverables']),'duplicate deliverable')
    for r in s['checks']:relpath(r['log_path'])
    require(len({x['log_path'] for x in s['checks']})==len(s['checks']),'check log cannot be reused under different IDs')
    for r in s['versions']:
        relpath(r['report_path']); require(re.fullmatch(r'reviews/review-[0-9]{6,}\.json',r['report_path']),'invalid review report path')
    require(len({x['report_path'] for x in s['versions']})==len(s['versions']),'duplicate review report path')
    for r in s['consistency_rules']:
        for loc in r['locations']:relpath(loc['path'])
    require(s['repair_round']<=s['repair_limit'],'repair budget exceeded')
    require(s['phase']!='ACCEPTED' or s['accepted_version'] is not None,'accepted phase requires accepted version')
    if s['accepted_version'] is not None: require(s['accepted_version'] in index['versions'] and index['versions'][s['accepted_version']]['verdict'] in ('ACCEPTED','ACCEPTED_WITH_WARNINGS'),'accepted version not in accepted history')
    require(s['baseline']['fingerprint']==digest(s['baseline']['files']),'baseline manifest fingerprint mismatch')
    for p in s['baseline']['files']:relpath(p)
    require(len({('mode' in r) for r in s['baseline']['files'].values()})<=1,'mixed baseline mode metadata')
    if 'execution' in s:
        import execution_guard as guard
        guard.validate(s)
    return s

def init_state(project,goal,request,baseline,domain,mode,allowed,protected,deletable):
    return validate({'schema_version':1,'skill_version':VERSION,'project_id':project,'goal':goal,'request':request,'revision':0,'created_at':now(),'updated_at':now(),'phase':'PLANNED','profile':{'domains':domain,'preferences':{},'constraints':[],'environment':{},'dependencies':[]},'scope':{'mode':mode,'allowed':allowed,'protected':protected,'deletable':deletable},'baseline':baseline,'accepted_version':None,'candidate_version':'candidate-1','repair_round':0,'repair_limit':3,'review_mode':'SEQUENTIAL_SELF_REVIEW','requirements':[],'tasks':[],'evidence':[],'claims':[],'checks':[],'bugs':[],'decisions':[],'lessons':[],'versions':[],'deliverables':[],'consistency_rules':[],'gates':{k:{'required':True,'status':'NOT_RUN','reason':'not yet evaluated','check_ids':[],'evidence_ids':[]} for k in GATES}})

def ready(s):
    tasks={r['id']:r for r in s['tasks']}; return [r['id'] for r in s['tasks'] if r['status']=='PENDING' and all(tasks[d]['status']=='DONE' for d in r['depends_on'])]

def check_records(s,root,fp):
    valid={}; issues=[]
    for c in s['checks']:
        if c['status']!='PASS': valid[c['id']]=False; continue
        try:
            require(c['candidate_fingerprint']==fp,'stale candidate fingerprint')
            require(c['exit_code']==0 and c['kind'] in ('AUTOMATED','MODEL_REVIEW','HUMAN_REVIEW'),'no successful observation')
            require(text(c['observed']) and text(c['expected']),'missing observation')
            require(file_record(safe(root,c['log_path']))['sha256']==c['log_sha256'],'log hash mismatch')
            if c['kind']=='AUTOMATED':
                rec=load(safe(root,c['log_path'])); require(rec['status']=='PASS' and rec['exit_code']==0 and rec['candidate_fingerprint']==fp and rec.get('before_fingerprint')==fp and rec['command']==c['command'] and rec.get('id',c['id'])==c['id'],'execution record mismatch')
            valid[c['id']]=True
        except (ValueError,OSError,KeyError,TypeError) as e: valid[c['id']]=False; issues.append(c['id']+': '+str(e))
    return valid,issues

def pointer(data,p):
    require(p=='' or p.startswith('/'),'invalid JSON pointer')
    for token in p.split('/')[1:]:
        require(not re.search(r'~(?![01])',token),'invalid JSON pointer escape'); token=token.replace('~1','/').replace('~0','~')
        if isinstance(data,list): require(re.fullmatch(r'0|[1-9][0-9]*',token),'invalid list index'); data=data[int(token)]
        else: data=data[token]
    return data

def consistency(root,rules):
    report=[]
    for r in rules:
        try:
            require(len(r['locations'])>=2,'need at least two locations'); values=[pointer(load(safe(root,x['path'])),x['pointer']) for x in r['locations']]
            report.append({'id':r['id'],'status':'PASS' if all(canonical(v)==canonical(values[0]) for v in values) else 'FAIL','values':values})
        except (ValueError,OSError,KeyError,IndexError,TypeError) as e: report.append({'id':r['id'],'status':'FAIL','reason':str(e)})
    return report

def review(s,baseline,candidate,records,enforce_execution_stage=True):
    validate(s); b=rootdir(baseline); c=rootdir(candidate); r=rootdir(records); separate(b,c);separate(b,r);separate(c,r)
    base=state_snapshot(s,b); cand=state_snapshot(s,c); d=diff(s['baseline'],cand); violations=[]
    if base['fingerprint']!=s['baseline']['fingerprint']: violations.append('baseline changed')
    for k,paths in d.items():
        for p in paths:
            if s['scope']['mode']!='edit' or not in_scope(p,s['scope']['allowed']) or in_scope(p,s['scope']['protected']) or (k=='deleted' and not in_scope(p,s['scope']['deletable'])): violations.append('unauthorized '+k+': '+p)
    valid,issues=check_records(s,r,cand['fingerprint'])
    cs=consistency(c,s['consistency_rules']); missing=[x['path'] for x in s['deliverables'] if x['required'] and (x['path'] not in cand['files'] or cand['files'][x['path']]['bytes']==0)]
    gates={k:dict(v) for k,v in s['gates'].items()}
    for key in ('requirements','integrity','delivery'):
        gates[key]['required']=True
        if gates[key]['status']=='NOT_APPLICABLE':gates[key].update(status='PARTIAL',reason='core gate cannot be excluded')
    ev={x['id']:x for x in s['evidence']}
    for k,g in gates.items():
        if g['status']=='PASS':
            # External/source assertions are not execution proof. A successful observed review/check is needed.
            if any(x['id'] in g['check_ids'] and x['status']=='FAIL' and x['candidate_fingerprint']==cand['fingerprint'] for x in s['checks']): g.update(status='FAIL',reason='linked check failed on current candidate')
            elif not g['check_ids'] or not all(valid.get(i,False) for i in g['check_ids']): g.update(status='PARTIAL',reason='missing or stale observed check')
            elif any(ev[i]['access'] in ('ACCESS_FAILED','UNVERIFIED') or ev[i]['support'] in ('CONTRADICTS','UNCERTAIN') for i in g['evidence_ids']): g.update(status='PARTIAL',reason='unresolved evidence')
    current_failures=[x['id'] for x in s['checks'] if x['status']=='FAIL' and x['candidate_fingerprint']==cand['fingerprint']]
    if current_failures:gates['regression'].update(status='FAIL',reason='current candidate has failed checks: '+', '.join(current_failures))
    if violations: gates['integrity'].update(status='FAIL',reason='; '.join(violations))
    if missing or not any(x['required'] for x in s['deliverables']): gates['delivery'].update(status='FAIL' if missing or gates['delivery']['status']=='FAIL' else 'PARTIAL',reason='missing/empty deliverables: '+', '.join(missing) if missing else 'no required deliverables declared')
    if any(x['status']=='FAIL' for x in cs):gates['consistency'].update(status='FAIL',reason='declared cross-artifact comparison failed')
    complete=[]; applicable=[]
    for q in s['requirements']:
        if q['coverage']=='OUT_OF_SCOPE':continue
        applicable.append(q['id'])
        if q['coverage'] in ('FULL','DIRECT') and q['check_ids'] and all(valid.get(i,False) for i in q['check_ids']): complete.append(q['id'])
    if not applicable or set(complete)!=set(applicable): gates['requirements'].update(status='PARTIAL' if gates['requirements']['status']!='FAIL' else 'FAIL',reason='requirements not fully demonstrated')
    unresolved=[x['id'] for x in s['bugs'] if x['severity'] in ('CRITICAL','HIGH') and (x['status']!='FIXED' or not all(valid.get(i,False) for i in x['check_ids']))]
    pending=[x['id'] for x in s['tasks'] if x['required'] and x['status']!='DONE']
    failed_claims=[x['id'] for x in s['claims'] if x['important'] and (x['status']!='SUPPORTED' or (x['check_ids'] and not all(valid.get(i,False) for i in x['check_ids'])) or any(ev[i]['support'] in ('CONTRADICTS','UNCERTAIN') or ev[i]['access'] in ('ACCESS_FAILED','UNVERIFIED') for i in x['evidence_ids']))]
    if failed_claims: gates['domain'].update(required=True,status='FAIL' if gates['domain']['status']=='FAIL' or any(x['status']=='REFUTED' and x['id'] in failed_claims for x in s['claims']) else 'PARTIAL',reason='important claims unresolved: '+', '.join(failed_claims))
    blockers=[k for k,g in gates.items() if g['status']=='FAIL' or (g['required'] and g['status']!='PASS')]
    optional=[k for k,g in gates.items() if not g['required'] and g['status'] not in ('PASS','NOT_APPLICABLE')]
    verdict='REJECTED' if blockers or unresolved or pending or violations else 'ACCEPTED_WITH_WARNINGS' if optional or issues else 'ACCEPTED'
    execution=None
    if s.get('execution_required') and 'execution' not in s:
        verdict='REJECTED';blockers.append('execution_contract')
    if 'execution' in s:
        import execution_guard as guard
        execution=guard.assessment(s,b,c,r,cand,enforce_execution_stage)
        if execution['blockers']:verdict='REJECTED'
        elif execution['warnings'] and verdict=='ACCEPTED':verdict='ACCEPTED_WITH_WARNINGS'
    return {'execution':execution,'verdict':verdict,'review_mode':s['review_mode'],'candidate':cand,'diff':d,'violations':violations,'gates':gates,'blocking_gates':blockers,'optional_warnings':optional,'invalid_checks':issues,'consistency':cs,'missing_deliverables':missing,'unresolved_high_bugs':unresolved,'unresolved_important_claims':failed_claims,'current_failed_checks':current_failures,'pending_required_tasks':pending,'coverage':{'demonstrated':len(complete),'applicable':len(applicable),'ratio':len(complete)/len(applicable) if applicable else None,'not_demonstrated':sorted(set(applicable)-set(complete))},'limitations':'Structural review of declared scope/checks, not proof of scientific truth, authority, independent review or secure sandboxing.'}

def commit(store,proposal,expected,execution_internal=False):
    store=rootdir(store); lock=store/'.commit.lock'
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    try:
        current=validate(load(store/'PROJECT_STATE.json')); validate(proposal)
        require(current['revision']==expected and proposal['revision']==expected,'stale revision')
        for k in ('schema_version','skill_version','project_id','created_at','baseline','scope','request','goal','accepted_version','versions','repair_limit'): require(current[k]==proposal[k],'immutable field changed: '+k)
        require(proposal['phase'] in {'PLANNED':('PLANNED','BUILDING'),'BUILDING':('BUILDING','REVIEWING'),'REVIEWING':('REVIEWING','BUILDING'),'ACCEPTED':('ACCEPTED',)}[current['phase']],'invalid workflow transition')
        import execution_guard as guard
        guard.update_guard(current,proposal,execution_internal)
        require(current.get('execution_required',False)==proposal.get('execution_required',False),'execution enforcement policy immutable')
        if current.get('execution_required') and 'execution' not in proposal:require(proposal['phase']=='PLANNED','attach execution contract before leaving planning')
        require(proposal['evidence'][:len(current['evidence'])]==current['evidence'],'evidence history is append-only; register a new source observation')
        # Observations are append-only. Preserve known important issues even during a repair.
        require(proposal['checks'][:len(current['checks'])]==current['checks'],'check history is append-only')
        proposed_bugs={x['id']:x for x in proposal['bugs']}
        severity={'LOW':0,'MEDIUM':1,'HIGH':2,'CRITICAL':3}
        for bug in current['bugs']:
            require(bug['id'] in proposed_bugs,'recorded bug cannot disappear: '+bug['id'])
            if bug['severity'] in ('HIGH','CRITICAL'):
                require(severity[proposed_bugs[bug['id']]['severity']]>=severity[bug['severity']],'high/critical bug cannot be downgraded: '+bug['id'])
        proposed_claims={x['id']:x for x in proposal['claims']}
        for claim in current['claims']:
            if claim['important']:
                other=proposed_claims.get(claim['id'],{})
                require(other.get('important') and all(other.get(k)==claim[k] for k in ('text','kind')),'important claim identity cannot disappear/change: '+claim['id'])
        if current['phase']!='PLANNED':
            require(current['review_mode']==proposal['review_mode'],'review mode locked after planning')
            require(all(current['gates'][k]['required']==proposal['gates'][k]['required'] for k in GATES),'gate applicability locked after planning')
            require([(x['id'],x['description'],x['coverage']=='OUT_OF_SCOPE') for x in current['requirements']]==[(x['id'],x['description'],x['coverage']=='OUT_OF_SCOPE') for x in proposal['requirements']],'requirements locked after planning')
            require([(x['id'],x['description'],x['depends_on'],x['requirement_ids']) for x in current['tasks'] if x['required']]==[(x['id'],x['description'],x['depends_on'],x['requirement_ids']) for x in proposal['tasks'] if x['required']],'required task contracts locked after planning')
            require(current['consistency_rules']==proposal['consistency_rules'],'consistency rules locked after planning')
            require(current['deliverables']==proposal['deliverables'],'deliverables locked after planning')
        inc=1 if current['phase']=='REVIEWING' and proposal['phase']=='BUILDING' else 0
        require(proposal['repair_round']==current['repair_round']+inc,'repair counter must match transition')
        require(current['phase']!='ACCEPTED','accepted version frozen; resume from accepted baseline')
        proposal=dict(proposal,revision=expected+1,updated_at=now());validate(proposal)
        write_revision(store,current,proposal);return proposal
    finally:lock.unlink()

def write_revision(store,current,proposal):
    history=store/'history'; history.mkdir(exist_ok=True);require(not history.is_symlink(),'history symlink')
    prior=history/f"revision-{current['revision']:06d}.json"
    if prior.exists():require(load(prior)==current,'history mismatch')
    else:fresh(prior,json_bytes(current))
    with tempfile.NamedTemporaryFile(dir=store,prefix='.state-',delete=False) as f: tmp=Path(f.name);f.write(json_bytes(proposal));f.flush();os.fsync(f.fileno())
    try: os.replace(tmp,store/'PROJECT_STATE.json')
    finally:tmp.unlink(missing_ok=True)

def record_review(store,baseline,candidate,records,expected,version,accept):
    store=rootdir(store)
    for other in (baseline,candidate,records):separate(store,rootdir(other))
    lock=store/'.commit.lock'; fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    try:
        s=validate(load(store/'PROJECT_STATE.json')); require(s['revision']==expected and s['phase']=='REVIEWING','stale revision or not reviewing')
        report=review(s,baseline,candidate,records)
        require((report['verdict']!='REJECTED')==accept,'review verdict incompatible with requested action: '+report['verdict']+' '+str(report['blocking_gates']))
        require(text(version) and version not in {v['id'] for v in s['versions']},'invalid/duplicate version')
        if accept and 'execution' in s:require(version==s['execution']['contract']['release_version'],'release version differs from locked contract')
        report_dir=store/'reviews';report_dir.mkdir(exist_ok=True);require(not report_dir.is_symlink(),'review directory symlink')
        rp=report_dir/f'review-{expected:06d}.json';payload=json_bytes(report)
        if rp.exists():require(load(rp)==report,'existing review mismatch')
        else:fresh(rp,payload)
        version_rec={'id':version,'verdict':report['verdict'],'fingerprint':report['candidate']['fingerprint'],'date':now(),'report_path':rp.relative_to(store).as_posix(),'report_sha256':file_record(rp)['sha256']}
        new=dict(s,revision=expected+1,updated_at=now(),phase='ACCEPTED' if accept else 'REVIEWING',accepted_version=version if accept else s['accepted_version'],versions=s['versions']+[version_rec],gates=report['gates'])
        if accept and 'execution' in new:
            import execution_guard as guard
            guard.event(new,'STATE_COMMITTED',report['candidate']['fingerprint'],'accepted review and state committed locally; host delivery not asserted')
        validate(new);write_revision(store,s,new);return report
    finally:lock.unlink()

def finalize(store,baseline,candidate,records,expected,version):
    return record_review(store,baseline,candidate,records,expected,version,True)

def record_rejection(store,baseline,candidate,records,expected,version):
    return record_review(store,baseline,candidate,records,expected,version,False)

def resume(previous,baseline,new_store,request,goal,mode,allowed,protected,deletable,execution_required=False):
    previous=rootdir(previous);b=rootdir(baseline);target=Path(new_store).resolve();separate(previous,b);separate(previous,target);separate(b,target)
    old=validate(load(previous/'PROJECT_STATE.json'));require(old['accepted_version'] is not None,'no accepted baseline in prior state');v=next(x for x in old['versions'] if x['id']==old['accepted_version'])
    # The accepted version can predate the current (possibly interrupted) cycle.
    # Choose its fingerprint policy from its verified report, not the current baseline.
    accepted_report=safe(previous,v['report_path']);require(file_record(accepted_report)['sha256']==v['report_sha256'],'prior review hash mismatch')
    accepted=load(accepted_report)['candidate']
    require(accepted['fingerprint']==v['fingerprint'] and digest(accepted['files'])==v['fingerprint'],'prior accepted snapshot mismatch')
    full=snapshot(b);snap=full if all('mode' in rec for rec in accepted['files'].values()) else content_snapshot(full)
    require(snap['fingerprint']==v['fingerprint'],'baseline is not last accepted version')
    s=init_state(old['project_id'],goal or old['goal'],request,full,old['profile']['domains'],mode,allowed,sorted(set(protected)|set(old['scope']['protected'])),deletable)
    # Preserve the accepted pointer, prior versions, preferences, decisions and lessons; current work starts with new requirements/checks.
    s.update(profile=old['profile'],accepted_version=old['accepted_version'],versions=old['versions'],decisions=old['decisions'],lessons=old['lessons'])
    if execution_required or old.get('execution_required') or 'execution' in old:s['execution_required']=True
    # Preflight all historical reports before publishing a new store.
    reports={}
    for rec in s['versions']:
        src=safe(previous,rec['report_path']);require(src.stat().st_size<=16*1024*1024,'prior review too large');raw=src.read_bytes();require(hashlib.sha256(raw).hexdigest()==rec['report_sha256'],'prior review hash mismatch');prior=json.loads(raw,object_pairs_hook=no_duplicates)
        require(prior['verdict']==rec['verdict'] and prior['candidate']['fingerprint']==rec['fingerprint'],'prior review does not match version record');reports[rec['report_path']]=raw
    # Keep available ledger history across successive resumes, deduplicated by actual bytes.
    prior_files={};total=0
    for name in snapshot(previous)['files']:
        if name=='prior/PROJECT_STATE.json' or re.fullmatch(r'prior/lineage/[0-9a-f]{64}\.json',name) or re.fullmatch(r'history/revision-[0-9]{6,}\.json',name):
            src=safe(previous,name);data=load(src);require(data.get('project_id')==old['project_id'],'historical ledger belongs to another project');raw=src.read_bytes();h=hashlib.sha256(raw).hexdigest()
            if name.startswith('prior/lineage/'):require(PurePosixPath(name).stem==h,'historical ledger hash mismatch')
            if h not in prior_files:total+=len(raw);require(total<=MAX_TOTAL,'historical ledger budget exceeded');prior_files[h]=raw
    s['revision']=old['revision']+1;validate(s)
    target.mkdir()
    try:
        (target/'prior'/'lineage').mkdir(parents=True);fresh(target/'prior'/'PROJECT_STATE.json',json_bytes(old))
        for h,raw in prior_files.items():fresh(target/'prior'/'lineage'/(h+'.json'),raw)
        for name,raw in reports.items():
            dst=target/name;dst.parent.mkdir(parents=True,exist_ok=True);fresh(dst,raw)
        fresh(target/'PROJECT_STATE.json',json_bytes(s))
    except BaseException:
        shutil.rmtree(target);raise
    return s

def run_check(candidate,records,name,command,timeout,include_modes=True):
    c=rootdir(candidate);r=rootdir(records);separate(c,r); require(re.fullmatch(r'[A-Za-z0-9_-]{1,80}',name),'invalid check id');require(command and 1<=timeout<=300,'command/timeout invalid')
    dest=r/(name+'.json');require(not dest.exists() and not dest.is_symlink(),'log already exists'); before_full=snapshot(c);before=before_full if include_modes else content_snapshot(before_full); start=time.monotonic(); rc=None; out=''; err=''; status='NOT_RUN'
    try:
        with tempfile.TemporaryFile() as stdout,tempfile.TemporaryFile() as stderr:
            p=subprocess.run(command,cwd=c,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,timeout=timeout,check=False);rc=p.returncode;status='PASS' if rc==0 else 'FAIL';stdout.seek(0);stderr.seek(0);out=stdout.read(65536).decode('utf-8','replace');err=stderr.read(65536).decode('utf-8','replace')
    except subprocess.TimeoutExpired:status='FAIL';err='timeout'
    except (FileNotFoundError,PermissionError):status='NOT_AVAILABLE';err='executable unavailable or lacks permission'
    except OSError as e:status='FAIL';err='execution failed: '+str(e)
    after_full=snapshot(c);after=after_full if include_modes else content_snapshot(after_full)
    if before_full['fingerprint']!=after_full['fingerprint']:status='FAIL';err+='\ncheck modified candidate content or mode; use isolated build or restore explicitly'
    observation={'id':name,'environment':{'python':sys.version,'platform':sys.platform},'status':status,'exit_code':rc,'command':command,'candidate_fingerprint':after['fingerprint'],'before_fingerprint':before['fingerprint'],'stdout':out,'stderr':err,'elapsed_seconds':round(time.monotonic()-start,3),'date':now(),'output_limit_bytes_per_stream':65536}
    fresh(dest,json_bytes(observation));return {'id':name,'kind':'AUTOMATED','status':status,'command':command,'exit_code':rc,'expected':'exit code 0; candidate unchanged','observed':status+': '+str(rc),'candidate_fingerprint':after['fingerprint'],'log_path':dest.name,'log_sha256':file_record(dest)['sha256']}

def dedup(root,paths,threshold=.8):
    root=rootdir(root);require(2<=len(paths)<=200 and len(set(paths))==len(paths) and .5<=threshold<=1,'dedup bounds: 2–200 unique files, threshold .5–1'); docs=[]
    for path in paths:
        p=safe(root,path);require(p.stat().st_size<=256000,'dedup text limit 256 KB');raw=p.read_text(encoding='utf-8');norm=unicodedata.normalize('NFKC',raw).casefold().translate(str.maketrans({'ي':'ی','ك':'ک','\u200c':' '}));tokens=re.findall(r'[^\W_]+',norm); grams=set(zip(tokens,tokens[1:]));docs.append((path,hashlib.sha256(p.read_bytes()).hexdigest(),grams))
    hits=[]
    for a,b in combinations(docs,2):
        score=len(a[2]&b[2])/len(a[2]|b[2]) if a[2]|b[2] else 0
        if a[1]==b[1] or score>=threshold:hits.append({'a':a[0],'b':b[0],'kind':'EXACT_BYTES' if a[1]==b[1] else 'LEXICAL_BIGRAM_CANDIDATE','score':1 if a[1]==b[1] else round(score,4),'decision':'REVIEW_ONLY'})
    return {'candidates':hits,'limitations':'Lexical similarity only; semantic equivalence, unique content and references require contextual review. No deletion.'}

def domain_check(root,kind,path=None,values=None):
    root=rootdir(root)
    if kind=='rational_equal':
        require(len(values or [])==2 and all(re.fullmatch(r'[+-]?(?:[0-9]{1,60}(?:/[0-9]{1,60}|\.[0-9]{1,60})?|\.[0-9]{1,60})',v) for v in values),'two bounded rational or decimal values required (no exponent)');actual=Fraction(values[0])==Fraction(values[1]);return {'status':'PASS' if actual else 'FAIL','scope':'exact rational equality only, not a proof of general theorem'}
    p=safe(root,path);require(p.stat().st_size<=2_000_000,'domain fixture too large')
    if kind=='python_syntax':
        try:ast.parse(p.read_text(encoding='utf-8'));return {'status':'PASS','scope':'Python syntax only'}
        except SyntaxError as e:return {'status':'FAIL','reason':str(e),'scope':'Python syntax only'}
    if kind=='csv_shape':
        try:
            with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.reader(f,strict=True))
            ok=bool(rows and rows[0] and all(x.strip() for x in rows[0]) and len(set(rows[0]))==len(rows[0]) and all(len(r)==len(rows[0]) for r in rows));return {'status':'PASS' if ok else 'FAIL','rows':max(0,len(rows)-1),'scope':'CSV shape/header only, not statistical validity'}
        except csv.Error as e:return {'status':'FAIL','reason':str(e)}
    raise ValueError('unsupported check')

FONT_EXTENSIONS={'.ttf','.otf','.woff','.woff2','.ttc'}
WINDOWS_DEVICES={'CON','PRN','AUX','NUL','CONIN$','CONOUT$'}|{f'{p}{i}' for p in ('COM','LPT') for i in '123456789¹²³'}

def portable_members(paths,directories=()):
    seen={}; files=set(paths); names=list(paths)+list(directories)
    require(len(set(names))==len(names),'duplicate archive member or file/directory collision')
    for path in names:
        parts=relpath(path).parts
        require(PurePosixPath(path).suffix.lower() not in FONT_EXTENSIONS,'font binaries excluded; record required font separately')
        for part in parts:
            require(not any(ord(ch)<32 or ch in '<>"|?*' for ch in part) and not part.endswith(('.', ' ')) and part.split('.')[0].rstrip(' ').upper() not in WINDOWS_DEVICES,'nonportable archive member: '+path)
        for n in range(1,len(parts)+1):
            prefix='/'.join(parts[:n]);key=unicodedata.normalize('NFC',prefix).casefold()
            require(key not in seen or seen[key]==prefix,'case/Unicode collision: '+path);seen[key]=prefix
            require(n==len(parts) or prefix not in files,'file/directory archive collision: '+path)

def package(root,paths,out):
    root=rootdir(root);out=Path(out);require(not out.resolve().is_relative_to(root),'archive must be outside source root');require(paths and len(paths)<=MAX_FILES,'empty/excess file list');portable_members(list(paths)+['ARTIFACT_MANIFEST.json'])
    require(out.parent.is_dir(),'archive parent must exist')
    if os.path.lexists(out):raise FileExistsError(str(out))
    manifest={};total=0
    for path in paths:
        p=safe(root,path);rec=file_record(p);rec['mode']=0o755 if p.stat().st_mode&0o111 else 0o644;total+=rec['bytes'];require(total<=MAX_TOTAL,'package size budget');manifest[path]=rec
    # Verify a temporary archive, then publish without overwriting an existing path.
    fd,name=tempfile.mkstemp(prefix='.package-',suffix='.zip',dir=out.parent);os.close(fd);tmp=Path(name)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for path,rec in sorted(manifest.items()):
                raw=safe(root,path).read_bytes();require(hashlib.sha256(raw).hexdigest()==rec['sha256'],'source changed while packaging')
                info=zipfile.ZipInfo(path);info.create_system=3;info.external_attr=(stat.S_IFREG|rec['mode'])<<16;info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,raw)
            z.writestr('ARTIFACT_MANIFEST.json',json_bytes({'files':manifest,'fingerprint':digest(manifest)}))
        result=verify_package(tmp);os.link(tmp,out);return result
    finally:tmp.unlink(missing_ok=True)

def verify_package(path):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist();names=[i.filename for i in infos];require(len(names)<=MAX_FILES+1,'excess archive members');portable_members(names);require(sum(i.file_size for i in infos)<=MAX_TOTAL+16*1024*1024,'archive budget')
        for i in infos:
            kind=stat.S_IFMT(i.external_attr>>16);require(not i.is_dir() and kind in (0,stat.S_IFREG) and i.file_size<=MAX_FILE,'unsafe archive member')
        require(z.getinfo('ARTIFACT_MANIFEST.json').file_size<=16*1024*1024,'manifest exceeds limit')
        m=json.loads(z.read('ARTIFACT_MANIFEST.json'),object_pairs_hook=no_duplicates);require(m['fingerprint']==digest(m['files']) and set(names)==set(m['files'])|{'ARTIFACT_MANIFEST.json'},'manifest mismatch')
        for p,rec in m['files'].items():
            raw=z.read(p);require(len(raw)==rec['bytes'] and hashlib.sha256(raw).hexdigest()==rec['sha256'],'archive hash mismatch: '+p)
            if 'mode' in rec:require(rec['mode'] in (0o644,0o755) and (z.getinfo(p).external_attr>>16)&0o7777==rec['mode'],'archive permission mismatch: '+p)
    return {'status':'PASS','files':len(m['files']),'fingerprint':m['fingerprint'],'scope':'archive integrity only, not rebuild or scientific validation'}

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='op',required=True)
    q=sub.add_parser('init');q.add_argument('--baseline',required=True);q.add_argument('--store',required=True);q.add_argument('--project',required=True);q.add_argument('--goal',required=True);q.add_argument('--request',required=True);q.add_argument('--domain',choices=DOMAINS,action='append',required=True);q.add_argument('--mode',choices=['inspect','edit'],default='inspect');q.add_argument('--allow',action='append',default=[]);q.add_argument('--protect',action='append',default=[]);q.add_argument('--delete',action='append',default=[]);q.add_argument('--legacy-workflow',action='store_true',help='explicit compatibility mode without 2.1 execution contract')
    q=sub.add_parser('snapshot');q.add_argument('root');q.add_argument('--legacy-content-only',action='store_true')
    q=sub.add_parser('status');q.add_argument('state')
    q=sub.add_parser('commit');q.add_argument('store');q.add_argument('proposal');q.add_argument('--expected',type=int,required=True)
    for op in ('review','finalize','record-rejection'):
        q=sub.add_parser(op);q.add_argument('state_or_store');q.add_argument('--baseline',required=True);q.add_argument('--candidate',required=True);q.add_argument('--records',required=True)
        if op!='review':q.add_argument('--expected',type=int,required=True);q.add_argument('--version',required=True)
    q=sub.add_parser('resume');q.add_argument('previous');q.add_argument('--baseline',required=True);q.add_argument('--store',required=True);q.add_argument('--request',required=True);q.add_argument('--goal');q.add_argument('--mode',choices=['inspect','edit'],default='inspect');q.add_argument('--allow',action='append',default=[]);q.add_argument('--protect',action='append',default=[]);q.add_argument('--delete',action='append',default=[]);q.add_argument('--legacy-workflow',action='store_true',help='explicit compatibility mode for older unguarded projects')
    q=sub.add_parser('check');q.add_argument('candidate');q.add_argument('records');q.add_argument('id');q.add_argument('--timeout',type=int,default=30);q.add_argument('--trusted-command',required=True,help='JSON argv, explicitly authorized and trusted; not sandboxed');q.add_argument('--legacy-content-only',action='store_true')
    q=sub.add_parser('dedup');q.add_argument('root');q.add_argument('paths',nargs='+');q.add_argument('--threshold',type=float,default=.8)
    q=sub.add_parser('domain');q.add_argument('root');q.add_argument('kind',choices=['rational_equal','python_syntax','csv_shape']);q.add_argument('--path');q.add_argument('--values',nargs=2)
    q=sub.add_parser('package');q.add_argument('root');q.add_argument('output');q.add_argument('paths',nargs='+')
    q=sub.add_parser('verify-package');q.add_argument('archive')
    a=p.parse_args()
    try:
        if a.op=='init':
            b=rootdir(a.baseline);store=Path(a.store).resolve();separate(b,store);s=init_state(a.project,a.goal,a.request,snapshot(b),a.domain,a.mode,a.allow,a.protect,a.delete);s['execution_required']=not a.legacy_workflow;store.mkdir();fresh(store/'PROJECT_STATE.json',json_bytes(s));result=s
        elif a.op=='snapshot':result=snapshot(a.root,not a.legacy_content_only)
        elif a.op=='status':
            s=validate(load(a.state));result={'state':s,'ready_tasks':ready(s)}
        elif a.op=='commit':result=commit(a.store,load(a.proposal),a.expected)
        elif a.op=='review':result=review(load(a.state_or_store),a.baseline,a.candidate,a.records)
        elif a.op=='finalize':result=finalize(a.state_or_store,a.baseline,a.candidate,a.records,a.expected,a.version)
        elif a.op=='record-rejection':result=record_rejection(a.state_or_store,a.baseline,a.candidate,a.records,a.expected,a.version)
        elif a.op=='resume':result=resume(a.previous,a.baseline,a.store,a.request,a.goal,a.mode,a.allow,a.protect,a.delete,execution_required=not a.legacy_workflow)
        elif a.op=='check':
            argv=json.loads(a.trusted_command);require(isinstance(argv,list) and argv and all(text(x) for x in argv),'command must be nonempty JSON string array');result=run_check(a.candidate,a.records,a.id,argv,a.timeout,not a.legacy_content_only)
        elif a.op=='dedup':result=dedup(a.root,a.paths,a.threshold)
        elif a.op=='domain':result=domain_check(a.root,a.kind,a.path,a.values)
        elif a.op=='package':result=package(a.root,a.paths,a.output)
        else:result=verify_package(a.archive)
        print(json_bytes(result).decode(),end='');return 1 if result.get('status') in ('FAIL','NOT_AVAILABLE','NOT_RUN') or result.get('verdict')=='REJECTED' else 0
    except (ValueError,OSError,KeyError,TypeError,IndexError,zipfile.BadZipFile,RuntimeError,ZeroDivisionError) as e:print(json.dumps({'status':'ERROR','reason':str(e)},ensure_ascii=False),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
