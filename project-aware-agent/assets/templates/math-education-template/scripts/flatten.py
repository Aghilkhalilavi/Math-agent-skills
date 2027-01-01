"""Generate self-contained LaTeX source from the modular template."""
from pathlib import Path
import argparse, re
ROOT=Path(__file__).resolve().parents[1]
def expand(path, stack=()):
    path=path.resolve()
    if not path.is_relative_to(ROOT) or path in stack: raise ValueError(f'unsafe or circular input: {path}')
    s=path.read_text(encoding='utf-8')
    if path.name=='mathbook.cls':
        s=re.sub(r'^\\(?:NeedsTeXFormat|ProvidesClass|LoadClass)\b.*\n','',s,flags=re.M)
        s='\\documentclass[12pt,a4paper]{article}\n'+s
    def sub(match):
        name=match.group(1)
        return '\n% ==== '+name+' ====\n'+expand(ROOT/name,stack+(path,))+'\n'
    s=re.sub(r'\\input\{([^{}]+)\}',sub,s)
    if path.name=='main.tex':
        s=s.replace(r'\documentclass{mathbook}',expand(ROOT/'mathbook.cls',stack+(path,)))
    return s
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('output',type=Path); args=p.parse_args()
    args.output.write_text(expand(ROOT/'main.tex'),encoding='utf-8')
