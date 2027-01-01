#!/usr/bin/env python3
"""Bounded lexical BM25 retrieval with exact source locators, not embeddings."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from retrieve_content import load, norm, SUPPORTED, safe_file, positive, rtl_word_candidate


def tokens(text):
    return re.findall(r'[^\W_]+', norm(text), flags=re.UNICODE)


def rank(root, query, limit=10, max_files=100, window=8):
    terms = set(tokens(query))
    if not terms or len(terms)>64:
        raise ValueError('query must contain 1–64 distinct terms')
    chunks, skipped = [], []
    seen = 0
    chars = 0
    stop = False
    def onerror(exc):
        skipped.append({'path':str(exc.filename), 'reason':'directory inaccessible'})
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=onerror):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and not (Path(directory)/d).is_symlink())
        for name in sorted(names):
            p = Path(directory)/name
            if name.startswith('.') or p.suffix.lower() not in SUPPORTED:
                continue
            if seen >= max_files or chars >= 4_000_000 or len(chunks) >= 50000:
                stop = True; break
            seen += 1
            rel = p.relative_to(root).as_posix()
            try:
                path = safe_file(root, rel)
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                units = load(root, rel)
                if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    raise ValueError('source changed during extraction')
            except (OSError, UnicodeError, ValueError, subprocess.TimeoutExpired) as exc:
                skipped.append({'path':rel,'reason':str(exc)}); continue
            for page, lines in units:
                if not any(x.strip() for x in lines):
                    skipped.append({'path':rel,'page':page,'reason':'no extractable text'}); continue
                for start in range(0,len(lines),window):
                    raw = '\n'.join(lines[start:start+window])
                    if chars+len(raw)>4_000_000 or len(chunks)>=50000:
                        stop=True; break
                    chars += len(raw)
                    words = tokens(raw)
                    if not words: continue
                    counts = Counter(words)
                    mode = 'DIRECT'
                    if page is not None and any(re.search(r'[\u0600-\u06ff]', t) for t in terms):
                        alternate = Counter(tokens(rtl_word_candidate(raw)))
                        if len(terms & alternate.keys()) > len(terms & counts.keys()):
                            counts = alternate
                            mode = 'RTL_WORD_REVERSAL_HEURISTIC'
                    chunks.append((rel,page,start+1,min(start+window,len(lines)),digest,raw,counts,len(words),mode))
                if stop: break
            if stop: break
        if stop: break
    n = len(chunks)
    df = Counter(t for c in chunks for t in terms if t in c[6])
    avg = sum(c[7] for c in chunks)/max(n,1)
    hits=[]
    for rel,page,start,end,digest,raw,counts,length,mode in chunks:
        score = 0.0
        for t in sorted(terms):
            f = counts[t]
            if f:
                idf = math.log1p((n-df[t]+0.5)/(df[t]+0.5))
                score += idf*f*2.2/(f+1.2*(.25+.75*length/avg))
        if score:
            hits.append({'path':rel,'page':page,'start':start,'end':end,'sha256':digest,'score':round(score,8),'text':raw[:8000],'text_truncated':len(raw)>8000,'matched_terms':sorted(t for t in terms if counts[t]),'match_mode':mode,'verification_required':mode != 'DIRECT'})
    hits.sort(key=lambda h:(-h['score'],h['path'],h['page'] or 0,h['start']))
    return {'mode':'BM25_LEXICAL','query':query,'matches':hits[:limit],'total_matches':len(hits),'chunks_indexed':n,'files_considered':seen,'coverage_limited':bool(skipped or stop),'result_limit_reached':len(hits)>limit,'skipped':skipped,'limitations':'No embeddings or OCR. PDF physical page and extracted line numbers; verify RTL visually. RTL_WORD_REVERSAL_HEURISTIC matches require visual confirmation. Scores rank this corpus only. Reopen source and compare SHA-256 before citing. Hidden paths and symlink directories excluded.'}


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--root',required=True,type=Path); p.add_argument('query'); p.add_argument('--limit',type=positive,default=10); p.add_argument('--max-files',type=positive,default=100); p.add_argument('--window',type=positive,default=8)
    a=p.parse_args()
    try:
        root=a.root.resolve(strict=True)
        if not root.is_dir() or a.limit>100 or a.max_files>200 or a.window>40: raise ValueError('invalid root or limits (100 hits, 200 files, 40 lines)')
        print(json.dumps(rank(root,a.query,a.limit,a.max_files,a.window),ensure_ascii=False,indent=2)); return 0
    except (OSError,ValueError) as e:
        print(json.dumps({'status':'ERROR','reason':str(e)}),file=sys.stderr); return 2

if __name__=='__main__': raise SystemExit(main())
