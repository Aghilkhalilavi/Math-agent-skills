#!/usr/bin/env python3
"""Run bundled or typed-template Lean proofs; never compile arbitrary model-generated source."""
import argparse, hashlib, json, os, re, stat, subprocess, sys, tempfile
from pathlib import Path
FIXTURE=Path(__file__).resolve().parent/'examples'/'TrustedDemo.lean'

def typed_claim(data):
    # Only integer arithmetic templates; never interpolate arbitrary user source.
    if not isinstance(data,dict) or set(data)!={'op','a','b','result'} or data['op'] not in ('add','sub','mul'):raise ValueError('only bounded integer add/sub/mul claims')
    if any(type(data[k]) is not int or abs(data[k])>1_000_000 for k in ('a','b','result')):raise ValueError('integer claim out of bounds')
    a,b,c=data['a'],data['b'],data['result'];op=data['op']
    value={'add':a+b,'sub':a-b,'mul':a*b}[op]
    symbol={'add':'+','sub':'-','mul':'*'}[op]
    statement=f'({a} : Int) {symbol} ({b} : Int) = ({c} : Int)'
    source=f'theorem mathAgentDemo : {statement} := by decide\n#print axioms mathAgentDemo\n'
    return value==c,source,statement
def check(executable=None,claim=None):
    if claim is not None:
        valid,source,statement=typed_claim(claim)
        if not valid:return {'status':'REFUTED_BY_EXACT_ARITHMETIC','statement':statement,'lean_checked':False}
        source_sha=hashlib.sha256(source.encode()).hexdigest()
    else:source=FIXTURE.read_text(encoding='utf-8');source_sha=hashlib.sha256(source.encode()).hexdigest();statement=None

    if executable is None:return {'status':'NOT_AVAILABLE','reason':'Provide explicit path to installed Lean binary; no automatic download.'}
    p=Path(executable)
    if not p.is_absolute() or not p.is_file() or not os.access(p,os.X_OK):return {'status':'NOT_AVAILABLE','reason':'Explicit executable path must be installed and executable.'}
    # No PATH lookup or elan toolchain installation; caller must select actual trusted Lean binary.
    if p.resolve().name not in ('lean','lean.exe') or 'elan' in str(p.resolve()).casefold():return {'status':'NOT_AVAILABLE','reason':'Require an actual Lean binary, not a toolchain manager shim.'}
    try:
        with tempfile.TemporaryDirectory(prefix='math-lean-') as d:
            target=Path(d)/'TrustedDemo.lean';target.write_text(source,encoding='utf-8')
            q=subprocess.run([str(p),str(target)],cwd=d,capture_output=True,text=True,timeout=15,check=False,env={k:v for k,v in os.environ.items() if k not in ('OPENAI_API_KEY','ANTHROPIC_API_KEY','GEMINI_API_KEY','GOOGLE_API_KEY','OPENROUTER_API_KEY')})
    except (OSError,subprocess.TimeoutExpired):return {'status':'NOT_RUN','reason':'Lean invocation failed or timed out.'}
    output=(q.stdout+'\n'+q.stderr)[:8000]; ok=q.returncode==0 and "'mathAgentDemo' does not depend on any axioms" in output and not re.search(r'\b(sorryAx|warning|error)\b',output,re.I)
    return {'status':'TRUSTED_FIXTURE_VERIFIED' if ok else 'REVIEW_REQUIRED','exit_code':q.returncode,'output':output,'scope':'Fixed or generated bounded integer proposition only; no Mathlib or arbitrary proof checked.','source_sha256':source_sha,'statement':statement,'lean_checked':ok}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--lean',help='absolute path to installed actual Lean executable');p.add_argument('--claim',type=Path,help='bounded integer claim JSON, never free Lean source');a=p.parse_args()
    try:
        from providers import strict_json
        if a.claim and (a.claim.is_symlink() or not stat.S_ISREG(a.claim.stat().st_mode) or not 0<a.claim.stat().st_size<=4096):raise ValueError('bounded regular claim JSON required')
        r=check(a.lean,strict_json(a.claim.read_text(encoding='utf-8')) if a.claim else None);print(json.dumps(r));return 0 if r['status']=='TRUSTED_FIXTURE_VERIFIED' else 3
    except (ValueError,TypeError,OSError) as e:print(json.dumps({'status':'NOT_RUN','reason':str(e)}));return 2
if __name__=='__main__':sys.exit(main())
