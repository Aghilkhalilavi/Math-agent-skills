#!/usr/bin/env python3
"""Read-only LaTeX revision previews; stdout only, no compilation or install."""
import argparse
import difflib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def source(path):
    if path.is_symlink() or not path.is_file() or path.suffix.lower() not in {'.tex','.sty','.cls'}:
        raise ValueError('expected regular .tex, .sty or .cls file')
    if path.stat().st_size>2_000_000: raise ValueError('source exceeds 2 MB')
    return path.read_text(encoding='utf-8-sig')


def preview(mode, old, new=None):
    a=source(old)
    b=source(new) if new is not None else None
    if mode=='diff':
        return ''.join(line if line.endswith('\n') else line+'\n\\ No newline at end of file\n' for line in difflib.unified_diff(a.splitlines(keepends=True),b.splitlines(keepends=True),fromfile='baseline/'+old.name,tofile='candidate/'+new.name))
    if mode=='latexdiff' and (old.suffix.lower()!='.tex' or new.suffix.lower()!='.tex'):
        raise ValueError('latexdiff requires .tex inputs')
    tool=shutil.which('latexdiff' if mode=='latexdiff' else 'latexindent')
    if not tool: raise ValueError('optional tool unavailable; no install attempted')
    with tempfile.TemporaryDirectory() as d:
        p=Path(d); (p/'old.tex').write_text(a,encoding='utf-8')
        if b is not None: (p/'new.tex').write_text(b,encoding='utf-8')
        cmd=[tool,'old.tex','new.tex'] if mode=='latexdiff' else [tool,'old.tex']
        r=subprocess.run(cmd,cwd=d,capture_output=True,timeout=45,check=False)
        if r.returncode: raise ValueError(f'{mode} failed ({r.returncode}): '+r.stderr.decode('utf-8',errors='replace')[:1000])
        if r.stderr: print(r.stderr.decode('utf-8',errors='replace')[:4000],file=sys.stderr)
        return r.stdout.decode('utf-8')


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('mode',choices=['diff','latexdiff','format']);p.add_argument('old',type=Path);p.add_argument('new',type=Path,nargs='?');a=p.parse_args()
    try:
        if (a.mode=='format') != (a.new is None): raise ValueError('format takes one source; diff modes take two')
        sys.stdout.write(preview(a.mode,a.old,a.new)); return 0
    except (OSError,ValueError,subprocess.TimeoutExpired) as e:
        print(f'ERROR: {e}',file=sys.stderr); return 2

if __name__=='__main__': raise SystemExit(main())
