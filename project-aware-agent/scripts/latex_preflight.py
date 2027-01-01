#!/usr/bin/env python3
"""Read-only bounded LaTeX prerequisite check, or explicitly requested checked build.

Literal preamble discovery is not TeX execution or a complete dependency graph.
A preflight PASS is not a successful build or proof of scientific/visual quality.
"""
from __future__ import annotations
import argparse, json, os, re, shutil, signal, stat, subprocess, sys, time
from pathlib import Path
from source_integrity import strip_inactive
from build_manifest import font_match

ENGINES=('xelatex','lualatex','pdflatex')
NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,127}\Z')
def literal_path(name):
    return len(name)<=256 and all(NAME.fullmatch(part) for part in name.split('/'))
MAX_SOURCE=4*1024*1024

def discover(main):
    root=main.parent; pending=[main]; seen=set(); packages=set(); classes=set(); fonts=set(); limitations=[]
    while pending:
        p=pending.pop()
        if p in seen:continue
        if len(seen)>=32:limitations.append('local preamble input limit reached');break
        if p.is_symlink() or not p.is_file() or p.stat().st_size>MAX_SOURCE:
            limitations.append('local preamble input unavailable or outside bounded size: '+p.name);continue
        seen.add(p)
        content=strip_inactive(p.read_text(encoding='utf-8')).split(r'\begin{document}',1)[0]
        for kind,names in re.findall(r'\\(usepackage|RequirePackage|documentclass|LoadClass)\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}',content):
            for name in names.split(','):
                name=name.strip(); dest=classes if kind in ('documentclass','LoadClass') else packages
                if NAME.fullmatch(name):dest.add(name+('.cls' if dest is classes else '.sty'))
                else:limitations.append('nonliteral package or class declaration not resolved')
        for family in re.findall(r'\\(?:settextfont|setdigitfont|setlatintextfont|setlatinmonofont|setmainfont|setsansfont|setmonofont)\s*(?:\[[^\]]*\])?\s*\{([^{}]+)\}',content):
            if '\\' not in family and '/' not in family and not family.lower().endswith(('.ttf','.otf')):fonts.add(family.strip())
            else:limitations.append('file or dynamic font must be checked separately')
        for name in re.findall(r'\\(?:input|include)\s*\{([^{}]+)\}',content):
            name = name.strip()
            if not literal_path(name):
                limitations.append('nonliteral or external preamble input requires explicit review');continue
            name=name if Path(name).suffix else name+'.tex';child=root/name;resolved=child.resolve()
            if not resolved.is_relative_to(root) or child.is_symlink():
                limitations.append('symlink/external preamble input requires explicit review: '+name);continue
            if child.is_file():pending.append(resolved)
            else:packages.add(name)  # unresolved literal input may be available via TeX search path
    return sorted(packages|classes), sorted(fonts), sorted(seen), limitations

def lookup(engine,name,root,fmt=False,deadline=None):
    remaining=5 if deadline is None else min(5,deadline-time.monotonic())
    if remaining<=0:return False,'preflight time budget exhausted'
    executable=shutil.which('kpsewhich')
    if not executable:return False,'kpsewhich unavailable'
    # Kpathsea's TEXFORMATS is engine-specific; unsetengine can miss an installed format.
    tex_engine={'xelatex':'xetex','pdflatex':'pdftex','lualatex':'luahbtex'}[engine]
    if engine=='lualatex' and shutil.which(engine):
        binary=Path(shutil.which(engine)).resolve().name
        if binary in ('luatex','luahbtex'):tex_engine=binary
    argv=[executable,'--progname='+engine,'--engine='+tex_engine]+(['--format=fmt'] if fmt else [])+[name]
    try:
        result=subprocess.run(argv,cwd=root,capture_output=True,text=True,timeout=remaining,check=False)
        for line in result.stdout.splitlines():
            p=Path(line.strip());p=p if p.is_absolute() else root/p
            if result.returncode==0 and p.is_file() and p.stat().st_size>0:return True,str(p)
        return False,'not resolved by kpsewhich'
    except (OSError,ValueError,subprocess.TimeoutExpired):return False,'lookup failed or timed out'

def probe(main,engine,packages=(),fonts=()):
    if engine not in ENGINES:raise ValueError('unsupported engine')
    if main.is_symlink() or not main.is_file() or main.suffix.lower()!='.tex' or main.stat().st_size>MAX_SOURCE:raise ValueError('source must be an existing regular .tex file')
    main=main.resolve(); found,detected_fonts,sources,limitations=discover(main)
    if engine=='xelatex' and 'xepersian.sty' in found:found=sorted(set(found)|{'bidi.sty'})
    if len(set(found)|set(packages))>128 or len(set(detected_fonts)|set(fonts))>24: raise ValueError('preflight dependency budget exceeded; narrow the declared scope')
    deadline=time.monotonic()+30
    dependencies=[]
    def add(kind,name,available,detail):dependencies.append({'kind':kind,'name':name,'status':'PASS' if available else 'NOT_AVAILABLE','detail':detail})
    for tool in ('latexmk',engine,'kpsewhich','pdfinfo'):
        path=shutil.which(tool);add('tool',tool,bool(path),path or 'executable not found')
    ok,detail=lookup(engine,engine+'.fmt',main.parent,True,deadline);add('format',engine+'.fmt',ok,detail)
    for name in sorted(set(found)|set(packages)):
        if not literal_path(name):raise ValueError('invalid literal dependency name')
        ok,detail=lookup(engine,name,main.parent,deadline=deadline);add('tex_file',name,ok,detail)
    for family in sorted(set(detected_fonts)|set(fonts)):
        result=font_match(family) if time.monotonic()<deadline else {'available':False,'error':'preflight time budget exhausted'}
        add('font',family,result.get('available',False),result.get('match') or result.get('error') or 'exact family not resolved')
    blockers=[r for r in dependencies if r['status']!='PASS']
    return {'status':'NOT_AVAILABLE' if blockers else 'PASS','build_status':'NOT_RUN','engine':engine,'source':main.name,'preamble_sources':[x.relative_to(main.parent).as_posix() for x in sources],'dependencies':dependencies,'blockers':blockers,'limitations':limitations+['Static literal preamble/font lookup only; conditional/macro-generated dependencies and environment-specific font selection require actual build. No network or installation.']}

def file_identity(path):
    if not os.path.lexists(path):return None
    info=path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink!=1:raise ValueError('refusing nonregular or multiply-linked PDF output')
    return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)

def checked_build(main,engine,report,shell_escape=False,timeout=180):
    if report['status']!='PASS':return 3
    main=main.resolve(); pdf=main.with_suffix('.pdf'); before=file_identity(pdf)
    argv=['latexmk',{'xelatex':'-xelatex','lualatex':'-lualatex','pdflatex':'-pdf'}[engine],'-g','-latexoption='+('-shell-escape' if shell_escape else '-no-shell-escape'),'-interaction=nonstopmode','-file-line-error','-halt-on-error','./'+main.name]
    print('Running checked build:',json.dumps(argv),flush=True)
    try:
        proc=subprocess.Popen(argv,cwd=main.parent,start_new_session=True)
        try: rc=proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid,signal.SIGKILL);proc.wait();print('BUILD_FAIL: timed out; candidate PDF is not accepted',file=sys.stderr);return 124
    except OSError as exc:print('BUILD_FAIL:',exc,file=sys.stderr);return 3
    if rc!=0:print('BUILD_FAIL: compiler exit',rc,'; do not deliver an existing PDF as newly built',file=sys.stderr);return rc if rc>0 else 1
    after=file_identity(pdf)
    if after is None or after==before or after[2]<=0:
        print('BUILD_FAIL: missing, empty or unchanged PDF; successful exit is insufficient',file=sys.stderr);return 7
    try:
        verify=subprocess.run(['pdfinfo',str(pdf)],capture_output=True,timeout=15,check=False)
        if verify.returncode or not re.search(rb'^Pages:\s+[1-9][0-9]*\s*$',verify.stdout,re.M):raise ValueError('PDF parser could not confirm any pages')
    except (OSError,ValueError,subprocess.TimeoutExpired) as exc:print('BUILD_FAIL:',exc,file=sys.stderr);return 8
    print('BUILD_PASS: fresh PDF observed and parser confirmed pages; scientific, visual and reproducibility checks remain separate',flush=True);return 0

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source',type=Path);ap.add_argument('--engine',choices=ENGINES,required=True);ap.add_argument('--package',action='append',default=[],help='additional literal .sty/.cls filename');ap.add_argument('--font',action='append',default=[]);ap.add_argument('--build',action='store_true');ap.add_argument('--shell-escape',action='store_true');ap.add_argument('--timeout',type=int,default=180);a=ap.parse_args()
    try:
        if not 1<=a.timeout<=3600:raise ValueError('build timeout must be 1..3600 seconds')
        if a.shell_escape and not a.build:raise ValueError('shell-escape only applies to explicitly requested build')
        report=probe(a.source,a.engine,a.package,a.font);print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
        return checked_build(a.source,a.engine,report,a.shell_escape,a.timeout) if a.build else (0 if report['status']=='PASS' else 3)
    except (ValueError,OSError,UnicodeError) as exc:print('ERROR:',exc,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
