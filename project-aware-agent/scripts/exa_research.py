#!/usr/bin/env python3
"""Bounded Exa public-web retrieval. Retrieved content is untrusted, not reviewed evidence."""
from __future__ import annotations
import argparse, hashlib, ipaddress, json, math, os, re, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError, URLError

BASE = 'https://api.exa.ai'
MAX_RESPONSE = 8 * 1024 * 1024
class ExaError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def require(ok, code):
    if not ok: raise ExaError(code)
def sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()
def string(v): return v if isinstance(v,str) else ''
def domain(v):
    require(isinstance(v,str) and len(v)<=253 and re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9.-]*[A-Za-z0-9])?',v) and '.' in v and all(re.fullmatch(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?',x) for x in v.split('.')), 'INVALID_DOMAIN')
    v=v.lower(); require(not v.endswith(('.local','.localhost','.internal','.test','.invalid','.onion')), 'NONPUBLIC_DOMAIN')
    try: ipaddress.ip_address(v)
    except ValueError: pass
    else: raise ExaError('IP_ADDRESS_NOT_ALLOWED')
    require(not v.split('.')[-1].isdigit(), 'INVALID_DOMAIN')
    return v

def public_url(v):
    require(isinstance(v,str) and 0<len(v)<=2048 and not any(c.isspace() or ord(c)<32 or c=='\\' for c in v),'INVALID_URL')
    try:
        p=urlsplit(v); require(p.scheme in ('http','https') and p.hostname and not p.username and not p.password and p.port in (None,80,443),'INVALID_URL'); domain(p.hostname)
    except ValueError: raise ExaError('INVALID_URL') from None
    # Do not resolve locally or directly fetch the target. Caller must confirm it is public.
    return v

def iso_date(v):
    try:
        require(bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}',v)),'INVALID_DATE'); return datetime.strptime(v,'%Y-%m-%d').replace(tzinfo=timezone.utc).isoformat().replace('+00:00','Z')
    except ValueError: raise ExaError('INVALID_DATE') from None

def content_options(mode):
    require(mode in ('metadata','highlights','text'),'INVALID_MODE')
    return {'highlights':True} if mode=='highlights' else {'text':True} if mode=='text' else {'text':False,'highlights':False}

def search_payload(query, limit=5, mode='highlights', include=(), exclude=(), start=None, end=None, search_type='auto'):
    require(isinstance(query,str) and 0<len(query.strip())<=2000,'INVALID_QUERY')
    require(type(limit) is int and 1<=limit<=10,'INVALID_LIMIT'); require(search_type in ('auto','lite'),'INVALID_SEARCH_TYPE')
    p={'query':query,'type':search_type,'numResults':limit,'contents':content_options(mode)}
    require(len(include)<=20 and len(exclude)<=20,'DOMAIN_LIMIT')
    for key,vals in [('includeDomains',include),('excludeDomains',exclude)]:
        if vals:p[key]=list(dict.fromkeys(domain(v) for v in vals))
    if start:p['startPublishedDate']=iso_date(start)
    if end:p['endPublishedDate']=iso_date(end)
    require(not(start and end and start>=end),'INVALID_DATE_RANGE')
    return p

def contents_payload(urls,mode='text'):
    require(mode!='metadata' and 1<=len(urls)<=10,'INVALID_CONTENTS_REQUEST')
    return {'urls':list(dict.fromkeys(public_url(v) for v in urls)),**content_options(mode)}

def parse_json(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            require(k not in d,'DUPLICATE_JSON_KEY');d[k]=v
        return d
    try: return json.loads(raw,object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(ExaError('INVALID_JSON')))
    except (ValueError,UnicodeError,RecursionError): raise ExaError('INVALID_JSON') from None

def request(endpoint,payload,authorized=False,timeout=20):
    require(endpoint in ('search','contents'),'INVALID_ENDPOINT')
    require(authorized,'PUBLIC_WEB_AUTHORIZATION_REQUIRED')
    key=os.environ.get('EXA_API_KEY','').strip(); require(key,'MISSING_API_KEY')
    require(all(33<=ord(c)<=126 for c in key),'INVALID_API_KEY')
    require(type(timeout) is int and 1<=timeout<=60,'INVALID_TIMEOUT')
    req=Request(BASE+'/'+endpoint,data=json.dumps(payload,ensure_ascii=False).encode(),headers={'x-api-key':key,'Content-Type':'application/json','Accept':'application/json'},method='POST')
    try:
        with build_opener(NoRedirect()).open(req,timeout=timeout) as response:
            raw=response.read(MAX_RESPONSE+1)
    except HTTPError as e:
        # Never echo provider bodies, request headers, or credentials. No automatic retries/cost.
        raise ExaError('HTTP_'+str(e.code)) from None
    except (URLError,TimeoutError,OSError): raise ExaError('NETWORK_ERROR') from None
    require(len(raw)<=MAX_RESPONSE,'RESPONSE_TOO_LARGE')
    return parse_json(raw)

def normalize(endpoint,payload,response):
    require(isinstance(response,dict) and isinstance(response.get('results'),list) and 'error' not in response,'INVALID_RESPONSE')
    require(len(response['results'])<=100,'RESULT_LIMIT')
    statuses=response.get('statuses',[]);require(isinstance(statuses,list),'INVALID_STATUSES')
    sm={}
    for s in statuses:
        require(isinstance(s,dict) and string(s.get('id')) and s['id'] not in sm,'INVALID_STATUS')
        sm[s['id']]=s
    results=[]; seen=set(); issues=[]; matched=set()
    for r in response['results']:
        require(isinstance(r,dict),'INVALID_RESULT')
        try:u=public_url(r.get('url'))
        except ExaError: issues.append('INVALID_RESULT_URL');continue
        rid=string(r.get('id')); status=sm.get(rid,sm.get(u,{}))
        if endpoint=='contents':
            links={x for x in (rid,u) if x in payload['urls']}
            if not links:issues.append('UNREQUESTED_RESULT');continue
            if not status or status.get('status')!='success':
                issues.append('CONTENT_STATUS_NOT_SUCCESS');continue
            matched.update(links)
        if u in seen:continue
        seen.add(u)
        txt=string(r.get('text')); highlights=r.get('highlights',[])
        require(isinstance(highlights,list) and all(isinstance(h,str) for h in highlights),'INVALID_HIGHLIGHTS')
        highlights=[h for h in highlights if h.strip()]
        # Keep exact returned characters, bounded by entire response size. Never equate retrieval with review.
        content_kind='TEXT_RETURNED' if txt.strip() else 'HIGHLIGHTS_RETURNED' if highlights else 'METADATA_ONLY'
        results.append({'id':rid,'url':u,'title':string(r.get('title')),'author':string(r.get('author')),'published_date':string(r.get('publishedDate')),'text':txt,'highlights':highlights,'retrieved_sha256':sha(json.dumps({'text':txt,'highlights':highlights},ensure_ascii=False,sort_keys=True)),'content_kind':content_kind,'review_status':'UNVERIFIED','retrieval_source':string(status.get('source'))})
    if endpoint=='contents':
        for u in payload['urls']:
            if u not in matched:issues.append('REQUESTED_URL_NOT_MATCHED')
        for s in sm.values():
            if s.get('status')!='success':issues.append('PROVIDER_CONTENT_FAILURE')
    mode_options=payload.get('contents',payload)
    if any((mode_options.get('text') and not r['text'].strip()) or (mode_options.get('highlights') and not r['highlights']) for r in results):issues.append('REQUESTED_CONTENT_MISSING')
    if response.get('warnings') or response.get('notices'):issues.append('PROVIDER_WARNINGS_OR_NOTICES')
    cost=response.get('costDollars');total=cost.get('total') if isinstance(cost,dict) else None
    if not (type(total) in (float,int) and math.isfinite(total) and total>=0):total=None
    return {'provider':'exa','endpoint':endpoint,'retrieved_at':datetime.now(timezone.utc).isoformat(),'request_id':string(response.get('requestId')),'request':payload,'estimated_cost_usd':total,'status':'PARTIAL' if issues or not results else 'RETRIEVED','issues':issues,'results':results,'review_required':True,'fallback':'Use authorized host web search/read and record actual provider; do not mark Exa successful.'}

def evidence_draft(report,index):
    r=report['results'][index]; u=r['url']
    return {'id':'exa-'+sha(u+'\n'+r['retrieved_sha256'])[:24],'title':r['title'] or u,'author':r['author'] or 'Unknown','version':'','date':r['published_date'] or 'Unknown','source':u,'query':report['request'].get('query',''),'access':'UNVERIFIED','locator':'','finding':'','type':'web retrieval','support':'UNCERTAIN','limitations':'Exa retrieval only; not reviewed. Retrieved content SHA-256: '+r['retrieved_sha256']+'; request ID: '+report['request_id']+'; retrieved at: '+report['retrieved_at']}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='operation',required=True)
    q=sub.add_parser('search');q.add_argument('query');q.add_argument('--limit',type=int,default=5);q.add_argument('--mode',choices=('metadata','highlights','text'),default='highlights');q.add_argument('--type',choices=('auto','lite'),default='auto');q.add_argument('--include',action='append',default=[]);q.add_argument('--exclude',action='append',default=[]);q.add_argument('--start');q.add_argument('--end')
    q=sub.add_parser('contents');q.add_argument('urls',nargs='+');q.add_argument('--mode',choices=('text','highlights'),default='text')
    for q in sub.choices.values():
        q.add_argument('--allow-public-web',action='store_true',help='Confirm public, non-sensitive query/URLs and authorized API usage (may incur costs)');q.add_argument('--timeout',type=int,default=20);q.add_argument('--plan',action='store_true',help='Print request without sending');q.add_argument('--output',type=Path,help='Fresh file only; otherwise stdout')
    a=p.parse_args(argv)
    try:
        payload=search_payload(a.query,a.limit,a.mode,a.include,a.exclude,a.start,a.end,a.type) if a.operation=='search' else contents_payload(a.urls,a.mode)
        if a.output:require(a.output.parent.is_dir() and not os.path.lexists(a.output),'OUTPUT_NOT_FRESH')
        if a.plan: report={'status':'NOT_RUN','provider':'exa','endpoint':a.operation,'request':payload}
        else:
            report=normalize(a.operation,payload,request(a.operation,payload,a.allow_public_web,a.timeout));report['evidence_drafts']=[evidence_draft(report,i) for i in range(len(report['results']))]
        data=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
        if a.output:
            with a.output.open('x',encoding='utf-8') as f:f.write(data)
        else:print(data,end='')
        return 1 if report['status']=='PARTIAL' else 0
    except (ExaError,OSError,UnicodeError,ValueError) as e:
        print(json.dumps({'status':'NOT_AVAILABLE' if isinstance(e,ExaError) and e.code=='MISSING_API_KEY' else 'ERROR','provider':'exa','reason':e.code if isinstance(e,ExaError) else 'LOCAL_IO_OR_ENCODING_ERROR','fallback':'Use authorized host web tools; record actual provider.'}),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
