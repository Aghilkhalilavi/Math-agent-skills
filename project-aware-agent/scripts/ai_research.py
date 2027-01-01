#!/usr/bin/env python3
"""Bounded multi-provider research. Discovery and model opinions are NOT verified evidence."""
from __future__ import annotations
import argparse, json, os, re, sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, build_opener
from urllib.error import HTTPError, URLError
from exa_research import ExaError, NoRedirect, MAX_RESPONSE, require, parse_json, public_url, sha, string

KEYS = {'tavily':'TAVILY_API_KEY','openrouter':'OPENROUTER_API_KEY','gemini':'GEMINI_API_KEY','perplexity':'PERPLEXITY_API_KEY'}
PORTALS = {'gemini':'https://gemini.google.com/', 'perplexity':'https://www.perplexity.ai/', 'claude':'https://claude.ai/', 'deepseek':'https://chat.deepseek.com/', 'qwen':'https://chat.qwen.ai/', 'grok':'https://grok.com/', 'mistral':'https://chat.mistral.ai/'}
FALLBACK = 'Use authorized host web search/read or manual handoff; report actual provider and never upgrade unverified evidence.'

def now(): return datetime.now(timezone.utc).isoformat()
def query_check(q):
    require(isinstance(q,str) and 0<len(q.strip()) and len(q)<=2000,'INVALID_QUERY')
    return q

def clean_url(u):
    u=public_url(u)
    from urllib.parse import urlsplit
    # Disallow user-supplied query strings/fragments in outbound URL extraction; can contain secrets.
    p=urlsplit(u); require(not p.query and not p.fragment,'URL_QUERY_OR_FRAGMENT_NOT_ALLOWED')
    return u

def plan(provider,operation,query='',urls=(),model=None,limit=5):
    require(provider in KEYS,'INVALID_PROVIDER')
    require(type(limit) is int and 1<=limit<=10,'INVALID_LIMIT')
    if operation=='extract':
        require(provider=='tavily' and isinstance(urls,(list,tuple)) and 1<=len(urls)<=5 and model is None,'INVALID_EXTRACTION')
        return 'https://api.tavily.com/extract',{'urls':list(dict.fromkeys(clean_url(u) for u in urls)), 'extract_depth':'basic','format':'markdown','include_images':False,'include_usage':True},'FREE_QUOTA_CONFIRMATION'
    q=query_check(query)
    if provider=='tavily' and operation=='search':
        require(model is None,'MODEL_NOT_SUPPORTED')
        return 'https://api.tavily.com/search',{'query':q,'search_depth':'basic','max_results':limit,'auto_parameters':False,'include_answer':False,'include_raw_content':True,'include_usage':True,'include_images':False},'FREE_QUOTA_CONFIRMATION'
    if provider=='perplexity' and operation=='search':
        require(model is None,'MODEL_NOT_SUPPORTED')
        return 'https://api.perplexity.ai/search',{'query':q,'max_results':limit},'POTENTIALLY_PAID'
    if provider=='gemini' and operation=='search':
        require(isinstance(model,str) and bool(re.fullmatch(r'gemini-[a-zA-Z0-9.-]{1,80}',model)),'EXPLICIT_GEMINI_MODEL_REQUIRED')
        return 'https://generativelanguage.googleapis.com/v1beta/models/'+model+':generateContent',{'contents':[{'parts':[{'text':q}]}],'tools':[{'google_search':{}}],'generationConfig':{'maxOutputTokens':1024}},'POTENTIALLY_PAID'
    if provider=='openrouter' and operation=='review':
        model=model or 'openrouter/free'
        require(model=='openrouter/free' or bool(re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+:free',model)), 'FREE_MODEL_REQUIRED')
        return 'https://openrouter.ai/api/v1/chat/completions',{'model':model,'messages':[{'role':'system','content':'Provide a second opinion only. You have no web search tool. Distinguish uncertainties and suggest primary sources to check. Do not invent citations.'},{'role':'user','content':q}],'max_tokens':1024,'stream':False,'provider':{'max_price':{'prompt':0,'completion':0}}},'FREE_MODEL_ONLY'
    raise ExaError('UNSUPPORTED_OPERATION')

def send(provider,url,payload,cost_class,*,allow_public=False,confirm_free=False,allow_paid=False,timeout=20):
    require(allow_public,'PUBLIC_WEB_AUTHORIZATION_REQUIRED')
    # Reject direct callers that try to route a provider credential elsewhere.
    from urllib.parse import urlsplit
    u=urlsplit(url)
    expected={'tavily':'api.tavily.com','perplexity':'api.perplexity.ai','gemini':'generativelanguage.googleapis.com','openrouter':'openrouter.ai'}
    require(provider in expected and u.scheme=='https' and u.netloc==expected[provider] and not u.query and not u.fragment,'INVALID_ENDPOINT')
    required_cost={'tavily':'FREE_QUOTA_CONFIRMATION','perplexity':'POTENTIALLY_PAID','gemini':'POTENTIALLY_PAID','openrouter':'FREE_MODEL_ONLY'}
    require(cost_class==required_cost[provider],'INVALID_COST_CLASS')
    if provider=='tavily':
        require(isinstance(payload,dict),'INVALID_PAYLOAD')
        if u.path=='/search': expected_plan=plan('tavily','search',payload.get('query'),limit=payload.get('max_results'))
        elif u.path=='/extract': expected_plan=plan('tavily','extract',urls=payload.get('urls',[]))
        else: raise ExaError('INVALID_ENDPOINT')
        require((url,payload,cost_class)==expected_plan,'UNSAFE_TAVILY_REQUEST')
    if provider=='perplexity':
        require(isinstance(payload,dict) and (url,payload,cost_class)==plan('perplexity','search',payload.get('query'),limit=payload.get('max_results')),'INVALID_ENDPOINT_OR_PAYLOAD')
    if provider=='gemini':
        require(bool(re.fullmatch(r'/v1beta/models/gemini-[a-zA-Z0-9.-]{1,80}:generateContent',u.path)),'INVALID_ENDPOINT')
    if provider=='openrouter':
        require(u.path=='/api/v1/chat/completions','INVALID_ENDPOINT')
        messages=payload.get('messages') if isinstance(payload,dict) else None
        require(isinstance(messages,list) and len(messages)==2 and isinstance(messages[1],dict),'UNSAFE_FREE_MODEL_REQUEST')
        require(payload==plan('openrouter','review',messages[1].get('content'),model=payload.get('model'))[1],'UNSAFE_FREE_MODEL_REQUEST')
    require(cost_class!='FREE_QUOTA_CONFIRMATION' or confirm_free or allow_paid,'CONFIRM_FREE_QUOTA_REQUIRED')
    require(cost_class!='POTENTIALLY_PAID' or allow_paid,'PAID_AUTHORIZATION_REQUIRED')
    require(type(timeout) is int and 1<=timeout<=60,'INVALID_TIMEOUT')
    key=os.environ.get(KEYS[provider],'').strip();require(key,'MISSING_API_KEY')
    require(all(33<=ord(c)<=126 for c in key),'INVALID_API_KEY')
    # URL is from plan(), never from an external response. No redirect, no retry.
    headers={'Content-Type':'application/json','Accept':'application/json'}
    headers.update({'x-goog-api-key':key} if provider=='gemini' else {'Authorization':'Bearer '+key})
    req=Request(url,data=json.dumps(payload,ensure_ascii=False).encode(),headers=headers,method='POST')
    try:
        with build_opener(NoRedirect()).open(req,timeout=timeout) as r: raw=r.read(MAX_RESPONSE+1)
    except HTTPError as e: raise ExaError('HTTP_'+str(e.code)) from None
    except (URLError,TimeoutError,OSError): raise ExaError('NETWORK_ERROR') from None
    require(len(raw)<=MAX_RESPONSE,'RESPONSE_TOO_LARGE')
    out=parse_json(raw);require(isinstance(out,dict) and 'error' not in out,'INVALID_RESPONSE')
    return out

def item(url,title='',text='',kind='METADATA_ONLY'):
    return {'url':public_url(url),'title':string(title),'text':string(text),'content_kind':kind,'review_status':'UNVERIFIED','retrieved_sha256':sha(string(text))}

def normalize(provider,operation,payload,data):
    require(isinstance(data,dict) and 'error' not in data,'INVALID_RESPONSE')
    out={'provider':provider,'operation':operation,'retrieved_at':now(),'status':'PARTIAL','results':[],'model_answer':'','model':None,'issues':[],'review_required':True,'fallback':FALLBACK}
    seen=set()
    def add(url,title='',text='',kind='METADATA_ONLY'):
        try: r=item(url,title,text,kind)
        except ExaError:out['issues'].append('INVALID_SOURCE_URL');return
        if r['url'] not in seen:out['results'].append(r);seen.add(r['url'])
    if provider in ('tavily','perplexity'):
        rows=data.get('results');require(isinstance(rows,list) and len(rows)<=100,'INVALID_RESULTS')
        for r in rows:
            require(isinstance(r,dict),'INVALID_RESULT')
            u=r.get('url')
            if operation=='extract' and u not in payload['urls']:out['issues'].append('UNREQUESTED_URL');continue
            raw=string(r.get('raw_content')); txt=raw or string(r.get('content')) or string(r.get('snippet'))
            add(u,r.get('title'),txt,'TEXT_RETURNED' if raw.strip() else 'EXCERPT_RETURNED' if txt.strip() else 'METADATA_ONLY')
        if operation=='extract':
            failed=data.get('failed_results',[]);require(isinstance(failed,list),'INVALID_FAILURES')
            if failed or any(u not in seen for u in payload['urls']):out['issues'].append('EXTRACTION_INCOMPLETE')
        if not out['results'] or any(not r['text'].strip() for r in out['results']):out['issues'].append('CONTENT_MISSING')
        if provider=='tavily' and any(r['content_kind']!='TEXT_RETURNED' for r in out['results']):out['issues'].append('RAW_CONTENT_MISSING')
    elif provider=='gemini':
        cs=data.get('candidates');require(isinstance(cs,list) and len(cs)==1 and isinstance(cs[0],dict),'INVALID_CANDIDATES');c=cs[0]
        content=c.get('content',{});require(isinstance(content,dict),'INVALID_CONTENT')
        parts=content.get('parts',[]);require(isinstance(parts,list),'INVALID_PARTS')
        out['model_answer']='\n'.join(string(p.get('text')) for p in parts if isinstance(p,dict) and not p.get('thought'))
        out['model']=string(data.get('modelVersion')) or None
        gm=c.get('groundingMetadata',{});require(isinstance(gm,dict),'INVALID_GROUNDING')
        chunks=gm.get('groundingChunks',[]);require(isinstance(chunks,list) and len(chunks)<=100,'INVALID_CHUNKS')
        for ch in chunks:
            require(isinstance(ch,dict),'INVALID_CHUNK');w=ch.get('web',{});require(isinstance(w,dict),'INVALID_WEB_CHUNK')
            if w:add(w.get('uri'),w.get('title'))
        if not seen or not out['model_answer'].strip():out['issues'].append('GROUNDING_OR_ANSWER_MISSING')
        if c.get('finishReason')!='STOP':out['issues'].append('INCOMPLETE_MODEL_RESPONSE')
        # Keep citation relationships as data. They are not verified source text.
        out['grounding_chunks']=chunks
        out['grounding_supports']=gm.get('groundingSupports',[])
        out['search_queries']=gm.get('webSearchQueries',[])
    elif provider=='openrouter':
        cs=data.get('choices');require(isinstance(cs,list) and len(cs)==1 and isinstance(cs[0],dict),'INVALID_CHOICES')
        c=cs[0];m=c.get('message');require(isinstance(m,dict),'INVALID_MESSAGE')
        out['model_answer']=string(m.get('content'));out['model']=string(data.get('model')) or None
        if not out['model_answer'].strip() or c.get('finish_reason')!='stop':out['issues'].append('INCOMPLETE_MODEL_RESPONSE')
        out['web_search_performed']=False
        usage=data.get('usage',{})
        if isinstance(usage,dict) and usage.get('cost') not in (0,None):out['issues'].append('UNEXPECTED_REPORTED_COST_STOP')
        # Never turn model-produced citations into retrieval evidence.
    else: raise ExaError('INVALID_PROVIDER')
    if data.get('warnings'):out['issues'].append('PROVIDER_WARNINGS')
    out['status']='PARTIAL' if out['issues'] else 'OPINION_RETURNED' if provider=='openrouter' else 'RETRIEVED'
    out['evidence_drafts']=[{'id':provider+'-'+sha(r['url']+'\n'+r['retrieved_sha256'])[:24],'title':r['title'] or r['url'],'author':'Unknown','version':'','date':'Unknown','source':r['url'],'query':string(payload.get('query')),'access':'UNVERIFIED','locator':'','finding':'','type':'web retrieval','support':'UNCERTAIN','limitations':f'{provider} discovery only; source requires review; SHA-256: '+r['retrieved_sha256']} for r in out['results']]
    return out

def handoff(provider,query):
    require(provider in PORTALS,'INVALID_PORTAL');q=query_check(query)
    return {'provider':provider,'portal':PORTALS[provider],'status':'NOT_RUN','manual':True,'prompt':'Public research question:\n'+q+'\nIf web search is available, search actual primary sources. Provide exact URLs, what each source supports, access limitations, and disagreements. If you did not search, state that explicitly. Do not invent references.','review_required':True}

def import_reply(provider,path):
    require(provider in PORTALS,'INVALID_PORTAL');require(path.is_file() and path.stat().st_size<=MAX_RESPONSE,'INVALID_IMPORT')
    with path.open('rb') as f:raw=f.read(MAX_RESPONSE+1)
    require(len(raw)<=MAX_RESPONSE,'RESPONSE_TOO_LARGE');text=raw.decode('utf-8');require(text.strip(),'EMPTY_IMPORT')
    return {'provider':provider,'status':'USER_SUPPLIED_UNVERIFIED','model_answer':text,'sha256':sha(text),'results':[],'evidence_drafts':[],'review_required':True,'web_search_performed':None,'fallback':FALLBACK}

def merge_reports(paths):
    """Offline exact-URL grouping; retain per-report provenance, never equate agreement with truth."""
    require(1<=len(paths)<=8,'INVALID_REPORT_COUNT')
    groups={}; reports=[]; issues=[]
    for i,path in enumerate(paths):
        require(path.is_file() and path.stat().st_size<=MAX_RESPONSE,'INVALID_REPORT')
        with path.open('rb') as f:raw=f.read(MAX_RESPONSE+1)
        require(len(raw)<=MAX_RESPONSE,'RESPONSE_TOO_LARGE');data=parse_json(raw)
        require(isinstance(data,dict) and data.get('provider') in set(KEYS)|set(PORTALS)|{'exa','searxng','ollama'},'INVALID_REPORT_PROVIDER')
        rows=data.get('results',[]);require(isinstance(rows,list) and len(rows)<=100,'INVALID_RESULTS')
        rid=sha(raw.decode('utf-8'));provider=data['provider']
        reports.append({'report_sha256':rid,'provider':provider,'reported_status':string(data.get('status')),'model_answer':string(data.get('model_answer')),'review_status':'UNVERIFIED'})
        for row in rows:
            require(isinstance(row,dict),'INVALID_RESULT')
            try:u=public_url(row.get('url'))
            except ExaError:issues.append('INVALID_SOURCE_URL');continue
            group=groups.setdefault(u,{'url':u,'occurrences':[],'review_status':'UNVERIFIED'})
            text=string(row.get('text'));group['occurrences'].append({'provider':provider,'report_sha256':rid,'title':string(row.get('title')),'text':text,'text_sha256':sha(text),'reported_kind':string(row.get('content_kind'))})
    return {'status':'UNVERIFIED_AGGREGATION','reports':reports,'sources':list(groups.values()),'issues':issues,'review_required':True,'warning':'Exact URL overlap is not independent confirmation. Open original sources and adjudicate claims.'}

def free_research(query,*,limit=5,model=None,allow_public=False,confirm_free=False,timeout=20,plan_only=False):
    """One bounded search + one external opinion; no paid or retry branch."""
    plans=[('tavily','search',plan('tavily','search',query,limit=limit)),('openrouter','review',plan('openrouter','review',query,model=model))]
    if plan_only:
        return {'status':'NOT_RUN','steps':[{'provider':p,'operation':o,'endpoint':x[0],'request':x[1],'cost_class':x[2]} for p,o,x in plans]}
    require(allow_public,'PUBLIC_WEB_AUTHORIZATION_REQUIRED')
    results=[]
    for provider,op,(url,payload,cost) in plans:
        try:
            data=send(provider,url,payload,cost,allow_public=True,confirm_free=confirm_free,timeout=timeout)
            result=normalize(provider,op,payload,data)
        except ExaError as e:
            result={'provider':provider,'status':'NOT_AVAILABLE' if e.code=='MISSING_API_KEY' else 'ERROR','reason':e.code,'results':[],'evidence_drafts':[]}
        results.append(result)
    complete=results[0]['status']=='RETRIEVED' and results[1]['status']=='OPINION_RETURNED'
    return {'status':'RETRIEVED_WITH_OPINION' if complete else 'PARTIAL','steps':results,'review_required':True,'fallback':FALLBACK}

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='operation',required=True)
    for op in ('search','review','extract','handoff','import'):
        a=sub.add_parser(op);a.add_argument('provider',choices=tuple(PORTALS) if op in ('handoff','import') else tuple(KEYS))
        if op=='extract':a.add_argument('urls',nargs='+')
        elif op=='import':a.add_argument('file',type=Path)
        else:a.add_argument('query')
        a.add_argument('--output',type=Path)
        if op not in ('handoff','import'):
            a.add_argument('--model');a.add_argument('--limit',type=int,default=5);a.add_argument('--plan',action='store_true');a.add_argument('--allow-public-web',action='store_true');a.add_argument('--confirm-free-quota',action='store_true');a.add_argument('--allow-paid',action='store_true');a.add_argument('--timeout',type=int,default=20)
    r=sub.add_parser('research');r.add_argument('query');r.add_argument('--model');r.add_argument('--limit',type=int,default=5);r.add_argument('--plan',action='store_true');r.add_argument('--allow-public-web',action='store_true');r.add_argument('--confirm-free-quota',action='store_true');r.add_argument('--timeout',type=int,default=20);r.add_argument('--output',type=Path)
    m=sub.add_parser('merge');m.add_argument('files',nargs='+',type=Path);m.add_argument('--output',type=Path)
    sub.add_parser('providers');a=p.parse_args(argv)
    try:
        if a.operation=='providers':
            print(json.dumps({'api':{n:{'key_configured':bool(os.environ.get(k,'').strip()),'live_status':'NOT_RUN'} for n,k in KEYS.items()},'manual_portals':PORTALS,'existing_exa':'scripts/exa_research.py','self_hosted':{'script':'scripts/local_ai_research.py','providers':['searxng','ollama'],'live_status':'NOT_RUN'}},indent=2));return 0
        if a.output:require(a.output.parent.is_dir() and not os.path.lexists(a.output),'OUTPUT_NOT_FRESH')
        if a.operation=='research':report=free_research(a.query,limit=a.limit,model=a.model,allow_public=a.allow_public_web,confirm_free=a.confirm_free_quota,timeout=a.timeout,plan_only=a.plan)
        elif a.operation=='merge':report=merge_reports(a.files)
        elif a.operation=='handoff':report=handoff(a.provider,a.query)
        elif a.operation=='import':report=import_reply(a.provider,a.file)
        else:
            url,payload,cost=plan(a.provider,a.operation,getattr(a,'query',''),getattr(a,'urls',()),a.model,a.limit)
            if a.plan:report={'provider':a.provider,'status':'NOT_RUN','endpoint':url,'request':payload,'cost_class':cost}
            else:
                data=send(a.provider,url,payload,cost,allow_public=a.allow_public_web,confirm_free=a.confirm_free_quota,allow_paid=a.allow_paid,timeout=a.timeout)
                report=normalize(a.provider,a.operation,payload,data);report['cost_class']=cost
        s=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n'
        if a.output:
            with a.output.open('x',encoding='utf-8') as f:f.write(s)
        else:print(s,end='')
        return 1 if report['status']=='PARTIAL' else 0
    except (ExaError,OSError,UnicodeError,ValueError,RecursionError) as e:
        code=e.code if isinstance(e,ExaError) else 'LOCAL_IO_OR_ENCODING_ERROR'
        print(json.dumps({'provider':getattr(a,'provider',None),'status':'NOT_AVAILABLE' if code=='MISSING_API_KEY' else 'ERROR','reason':code,'fallback':FALLBACK}),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
