#!/usr/bin/env python3
"""Prepare public Crossref and OpenAlex queries and normalize saved API JSON. No network calls."""
import argparse
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlencode, quote

DOI=re.compile(r'^10\.\d{4,9}/[^\s]+$',re.I)

def doi(value):
    if not isinstance(value,str): return None
    d=re.sub(r'^https?://(?:dx\.)?doi\.org/|^doi:\s*','',value.strip(),flags=re.I).lower()
    return d if DOI.fullmatch(d) else None

def query_url(query, rows, provider="crossref"):
    if not query.strip() or len(query)>500 or not 1<=rows<=50: raise ValueError('query 1–500 chars; rows 1–50')
    if provider=='openalex': return 'https://api.openalex.org/works?'+urlencode({'search':query,'per-page':rows})
    return 'https://api.crossref.org/works?'+urlencode({'query.bibliographic':query,'rows':rows})

def normalize(data):
    if not isinstance(data,dict): raise ValueError('expected API object')
    if data.get('status')!='ok': raise ValueError('Crossref response not ok')
    message=data.get('message')
    if not isinstance(message,dict): raise ValueError('missing message')
    items=message.get('items',[message] if 'DOI' in message else None)
    if not isinstance(items,list): raise ValueError('missing works')
    records=[]; skipped=[]; seen=set()
    for i,item in enumerate(items):
        if not isinstance(item,dict): skipped.append({'index':i,'reason':'not an object'});continue
        d=doi(item.get('DOI')); titles=item.get('title'); title=titles[0].strip() if isinstance(titles,list) and titles and isinstance(titles[0],str) else ''
        if not d or not title: skipped.append({'index':i,'reason':'missing valid DOI or title'});continue
        if d in seen: skipped.append({'index':i,'reason':'duplicate DOI'});continue
        seen.add(d)
        records.append({'doi':d,'title':title,'url':'https://doi.org/'+quote(d,safe='/'),'access_status':'METADATA_ONLY','full_text_reviewed':False,'verification_required':'Open authoritative source; imported JSON alone does not establish provenance or scientific validity.'})
    return {'records':records,'skipped':skipped,'source':'Crossref-format JSON','status':'IMPORTED_UNVERIFIED_METADATA'}

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='mode',required=True);q=s.add_parser('query');q.add_argument('text');q.add_argument('--rows',type=int,default=10);q.add_argument('--provider',choices=['crossref','openalex'],default='crossref');r=s.add_parser('import');r.add_argument('path',type=Path);a=p.parse_args()
    try:
        if a.mode=='query': result={'url':query_url(a.text,a.rows,a.provider),'status':'QUERY_PREPARED_NOT_EXECUTED','warning':'Send public terms only via authorized host web adapter.'}
        else:
            if a.path.is_symlink() or not a.path.is_file() or a.path.stat().st_size>10_000_000: raise ValueError('expected regular JSON file up to 10 MB')
            result=normalize(json.loads(a.path.read_text(encoding='utf-8-sig')))
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (OSError,ValueError) as e:
        print(f'ERROR: {e}',file=sys.stderr);return 2
if __name__=='__main__': raise SystemExit(main())
