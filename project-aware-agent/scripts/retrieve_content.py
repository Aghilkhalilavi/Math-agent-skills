#!/usr/bin/env python3
"""Read-only local search and range retrieval. JSON output; no network access."""
import argparse
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import unicodedata

TEXT = {'.txt', '.md', '.tex', '.bib', '.csv', '.tsv', '.json', '.yaml', '.yml', '.rst', '.log', '.py', '.sh', '.cls', '.sty', '.mmd'}
SUPPORTED = TEXT | {'.pdf'}
MAX_BYTES = 10 * 1024 * 1024
MAX_CHARS = 2_000_000
MAX_LINE = 4000


def norm(s):
    return unicodedata.normalize('NFKC', s).casefold().translate(str.maketrans({'ي':'ی','ك':'ک','ى':'ی','\u200c':' ', '\u200e':None, '\u200f':None, '\u061c':None, '\u202a':None, '\u202b':None, '\u202c':None, '\u202d':None, '\u202e':None, '\u2066':None, '\u2067':None, '\u2068':None, '\u2069':None, 'ە':'ه'}))


# Some PDF extractors emit visually ordered Arabic-script word characters,
# even when the words themselves are in reading order. Never change evidence.
# Only expose this as a secondary, explicitly marked search hypothesis.
RTL_RUN = re.compile(r"[\u0620-\u063f\u0641-\u064a\u066e-\u06d3\u06fa-\u06fc\u0750-\u077f\u08a0-\u08c9\u200c]+")
def rtl_word_candidate(s):
    s = unicodedata.normalize('NFKC', s)
    return norm(RTL_RUN.sub(lambda m: m.group()[::-1], s))


def positive(value):
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError('must be positive')
    return n


def safe_file(root, name):
    p = Path(name)
    if p.is_absolute() or '..' in p.parts:
        raise ValueError('use a relative path inside --root')
    cur = root
    for part in p.parts:
        cur = cur / part
        if cur.is_symlink():
            raise ValueError('symlinks are not read')
    if not cur.is_file() or not cur.resolve().is_relative_to(root):
        raise ValueError('not a regular file inside --root')
    if cur.suffix.lower() not in SUPPORTED:
        raise ValueError('unsupported file extension')
    if cur.stat().st_size > MAX_BYTES:
        raise ValueError('file exceeds 10 MiB limit')
    return cur


def load(root, name):
    p = safe_file(root, name)
    if p.suffix.lower() == '.pdf':
        if not shutil.which('pdftotext'):
            raise ValueError('pdftotext unavailable; use host PDF reader')
        result = subprocess.run(['pdftotext', '-enc', 'UTF-8', '-layout', str(p), '-'], capture_output=True, timeout=30, check=False)
        if result.returncode:
            raise ValueError('PDF text extraction failed (exit %d)' % result.returncode)
        raw = result.stdout.decode('utf-8')
        if not raw.strip():
            raise ValueError('no extractable PDF text; visual reading/OCR required')
        pages = raw.split('\f')
        if pages[-1] == '':
            pages.pop()
        units = [(i, s.splitlines()) for i, s in enumerate(pages, 1)]
    else:
        raw = p.read_text(encoding='utf-8-sig')
        if '\x00' in raw:
            raise ValueError('binary content in text file')
        units = [(None, raw.splitlines())]
    if len(raw) > MAX_CHARS:
        raise ValueError('extracted text exceeds 2 million characters; narrow source with host reader')
    return units


def entry(name, page, number, line):
    return {'path': name, 'page': page, 'line': number, 'text': line[:MAX_LINE], 'text_truncated': len(line)>MAX_LINE}


def search(root, args):
    q = norm(args.query).strip()
    if not q:
        raise ValueError('query is empty')
    terms = [q] if args.phrase else q.split()
    result = {'mode':'search', 'query':args.query, 'matches':[], 'skipped':[], 'files_read':0, 'coverage_limited':False, 'result_limit_reached':False}
    candidates = 0
    def walk_error(exc):
        result['skipped'].append({'path':str(exc.filename), 'reason':'directory inaccessible'})
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and not (Path(directory)/d).is_symlink())
        for f in sorted(files):
            p = Path(directory)/f
            if f.startswith('.') or p.suffix.lower() not in SUPPORTED:
                continue
            name = p.relative_to(root).as_posix()
            if candidates >= args.max_files:
                result['coverage_limited'] = True
                return result
            candidates += 1
            try:
                units = load(root, name)
            except (OSError, UnicodeError, ValueError, subprocess.TimeoutExpired) as exc:
                result['skipped'].append({'path':name,'reason':str(exc)})
                continue
            result['files_read'] += 1
            for page, lines in units:
                if page is not None and not any(line.strip() for line in lines):
                    result['skipped'].append({'path':name,'page':page,'reason':'page has no extractable text; visual reading required'})
                for i, line in enumerate(lines, 1):
                    direct = all(term in norm(line) for term in terms)
                    rtl_candidate = (not direct and page is not None and any('\u0600' <= ch <= '\u06ff' for ch in q) and all(term in rtl_word_candidate(line) for term in terms))
                    if direct or rtl_candidate:
                        if len(result['matches']) >= args.limit:
                            result['result_limit_reached'] = True
                            result['coverage_limited'] = True
                            return result
                        hit = entry(name, page, i, line)
                        hit['match_mode'] = 'RTL_WORD_REVERSAL_HEURISTIC' if rtl_candidate else 'NORMALIZED_LITERAL'
                        if rtl_candidate:
                            hit['verification_required'] = 'Open rendered PDF page; extracted RTL order is uncertain.'
                        result['matches'].append(hit)
    return result


def read(root, args):
    if args.end < args.start or args.end - args.start + 1 > 200:
        raise ValueError('range must be increasing and contain at most 200 lines')
    units = load(root, args.path)
    if units[0][0] is not None and args.page is None:
        raise ValueError('PDF read requires --page (1-based physical page)')
    if units[0][0] is None and args.page is not None:
        raise ValueError('--page applies only to PDFs')
    for page, lines in units:
        if page == args.page:
            if not lines or not any(s.strip() for s in lines):
                raise ValueError('selected page/file has no extractable text; use visual reader if PDF')
            if args.start > len(lines):
                raise ValueError('start line exceeds available lines')
            end = min(args.end, len(lines))
            return {'mode':'read','path':args.path,'page':page,'total_lines':len(lines),'start':args.start,'end':end,'lines':[entry(args.path,page,i,lines[i-1]) for i in range(args.start,end+1)],'range_clipped':end != args.end}
    raise ValueError('page not found')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root', required=True, type=Path, help='explicitly authorized local corpus')
    sub = ap.add_subparsers(dest='mode', required=True)
    s = sub.add_parser('search'); s.add_argument('query'); s.add_argument('--phrase', action='store_true'); s.add_argument('--limit',type=positive,default=30); s.add_argument('--max-files',type=positive,default=200)
    r = sub.add_parser('read'); r.add_argument('path'); r.add_argument('--page',type=positive); r.add_argument('--start',type=positive,default=1); r.add_argument('--end',type=positive,default=40)
    args = ap.parse_args()
    try:
        root = args.root.resolve(strict=True)
        if not root.is_dir():
            raise ValueError('--root must be a directory')
        if args.mode == 'search' and (args.limit > 200 or args.max_files > 1000):
            raise ValueError('maximum --limit 200 and --max-files 1000')
        result = search(root,args) if args.mode == 'search' else read(root,args)
        if result.get('skipped'):
            result['coverage_limited'] = True
        result['limitations'] = 'Text extraction only; not scientific verification. Search is line-level, ignores hidden paths, does not read symlinks or unsupported formats, and is not semantic search. PDF lines are extracted text, not original visual line numbers. RTL heuristic hits must be verified visually; no-hit is not proof of absence.'
        print(json.dumps(result,ensure_ascii=False,indent=2))
        return 0
    except (OSError, UnicodeError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({'status':'ERROR','reason':str(exc)},ensure_ascii=False),file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
