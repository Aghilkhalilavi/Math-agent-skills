#!/usr/bin/env python3
"""Validate registry consistency and preservation of original protected stem/options."""
from pathlib import Path
import hashlib, re
r=Path(__file__).resolve().parents[1]
q=(r/'chapters/03-question.tex').read_text(encoding='utf-8')
a=(r/'chapters/04-solution.tex').read_text(encoding='utf-8')
qi=re.findall(r'\\RegisterQuestion\{([A-Z0-9-]+)\}',q)
ai=re.findall(r'\\RegisterSolution\{([A-Z0-9-]+)\}',a)
assert qi and len(qi)==len(set(qi)) and len(ai)==len(set(ai)) and set(qi)==set(ai),(qi,ai)
first=re.search(r'\\begin\{questionbox\}\{صورت سؤال\}.*?\\end\{questionbox\}',q,re.S).group(0)
expected=(r/'tests/original-ra01.sha256').read_text().strip()
assert hashlib.sha256(first.encode()).hexdigest()==expected,'Original RA-01 changed'
print('PASS: protected RA-01 question/options; registry IDs unique and matched:', ', '.join(qi))
