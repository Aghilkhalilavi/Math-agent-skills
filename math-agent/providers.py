#!/usr/bin/env python3
"""Native provider wire adapters, explicit opt-in, no SDK or hidden fallback."""
from __future__ import annotations
import json, os, re, urllib.request, urllib.error
from dataclasses import dataclass
from typing import Any

MAX_RESPONSE=2_000_000
PROVIDERS=('openai','anthropic','gemini','ollama')
SECRETS={'openai':'OPENAI_API_KEY','anthropic':'ANTHROPIC_API_KEY','gemini':'GEMINI_API_KEY'}
TOOL_NAME='solve_math'
TOOL_DESC='Run a bounded exact math operation. See the supported operation contract in the instructions. Return the original result, status, and certificate; does not prove informal claims.'
TOOL_SCHEMA={'type':'object','properties':{'job_json':{'type':'string','description':'JSON object encoded as text, with kind and exact required fields'}},'required':['job_json'],'additionalProperties':False}
class ProviderError(RuntimeError):
    def __init__(self,message,reported_usage=None):
        super().__init__(message)
        self.reported_usage=reported_usage

def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def strict_json(raw, max_chars=16384):
    if not isinstance(raw,str) or len(raw)>max_chars or len(raw.encode('utf-8'))>max_chars*4:raise ValueError('JSON input exceeds limit')
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    def no_constant(_):raise ValueError('nonfinite JSON value')
    def no_float(_):raise ValueError('floating point inputs not supported')
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=no_constant,parse_float=no_float)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise ProviderError('HTTP redirect denied')

def http_post(url, data, headers, timeout):
    # Fixed endpoints only, proxy disabled for loopback; reject redirects to avoid credential leakage.
    raw=canonical(data).encode('utf-8')
    if len(raw)>MAX_RESPONSE:raise ProviderError('request exceeds limit')
    opener=urllib.request.build_opener(NoRedirect(),urllib.request.ProxyHandler({}))
    req=urllib.request.Request(url,data=raw,headers={'Content-Type':'application/json',**headers},method='POST')
    try:
        with opener.open(req,timeout=timeout) as f:payload=f.read(MAX_RESPONSE+1)
        if len(payload)>MAX_RESPONSE:raise ProviderError('response exceeds limit')
        obj=json.loads(payload)
        if not isinstance(obj,dict):raise ProviderError('expected object response')
        return obj
    except urllib.error.HTTPError as e:raise ProviderError(f'provider HTTP {e.code}; no retry') from None
    except (OSError,ValueError,TypeError) as e:raise ProviderError(f'provider transport/parsing failed ({type(e).__name__})') from None

def count(v):return v if type(v) is int and v>=0 else None
@dataclass(frozen=True)
class Usage:
    input_tokens:int|None
    output_tokens:int|None
    total_tokens:int|None
    details:dict
    def record(self):return {'input_tokens':self.input_tokens,'output_tokens':self.output_tokens,'total_tokens':self.total_tokens,'details':self.details,'actual_billed_cost_usd':None}

def consistent_total(i,o,t,*,allow_derived=False,reported=False):
    """Treat contradictory or invalid reported metering as unknown; never undercount."""
    if t is not None:
        if ((i is not None and t<i) or (o is not None and t<o)
                or (i is not None and o is not None and t<i+o)):
            return None
        return t
    if allow_derived and not reported and i is not None and o is not None:
        return i+o
    return None

def usage_of(provider,raw):
    if provider=='openai':
        u=raw.get('usage') or {}; i=count(u.get('input_tokens'));o=count(u.get('output_tokens'));t=count(u.get('total_tokens'));d={'cached_input_tokens':count((u.get('input_tokens_details') or {}).get('cached_tokens'))}
    elif provider=='anthropic':
        u=raw.get('usage') or {}; i=count(u.get('input_tokens'));o=count(u.get('output_tokens')); cr=count(u.get('cache_read_input_tokens'));cw=count(u.get('cache_creation_input_tokens'));d={'cache_read_input_tokens':cr,'cache_creation_input_tokens':cw}; i=i+(cr or 0)+(cw or 0) if i is not None else None;t=None
    elif provider=='gemini':
        u=raw.get('usageMetadata') or {};i=count(u.get('promptTokenCount'));o=count(u.get('candidatesTokenCount'));t=count(u.get('totalTokenCount'));d={'thought_tokens':count(u.get('thoughtsTokenCount')),'cached_input_tokens':count(u.get('cachedContentTokenCount'))}
        # totalTokenCount includes extra categories; do not infer missing totals.
        return Usage(i,o,consistent_total(i,o,t,reported='totalTokenCount' in u),d)
    else:
        i=count(raw.get('prompt_eval_count'));o=count(raw.get('eval_count'));t=None;d={'cached_input_tokens':count(raw.get('prompt_eval_cached_count')),'total_duration_ns':count(raw.get('total_duration'))}
    return Usage(i,o,consistent_total(i,o,t,allow_derived=True,reported=provider=='openai' and 'total_tokens' in u),d)
@dataclass(frozen=True)
class Call:
    id:str
    name:str
    arguments:dict
    provider_id:str|None=None
@dataclass
class Turn:
    text:str
    calls:list[Call]
    usage:Usage
    native:Any
    response_id:str|None
    model_reported:str|None

def args_obj(x):
    if isinstance(x,str):x=strict_json(x,32768)
    if not isinstance(x,dict) or len(canonical(x))>32768:raise ProviderError('malformed tool arguments')
    return x

class Provider:
    def __init__(self,name,model,*,allow_network=False,allow_paid=False,transport=None):
        if name not in PROVIDERS:raise ValueError('unknown provider')
        if not isinstance(model,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}',model) or '..' in model:raise ValueError('invalid model name')
        if name=='gemini' and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,127}',model):raise ValueError('Gemini expects bare model ID')
        if name=='ollama' and ('cloud' in model.lower() or '/' in model):raise ValueError('select an explicitly installed, non-cloud local model; namespaced models not supported by this adapter')
        self.name=name;self.model=model;self.fixture=transport is not None;self.transport=transport or http_post;self.headers={}
        self.url={'openai':'https://api.openai.com/v1/responses','anthropic':'https://api.anthropic.com/v1/messages','gemini':f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent','ollama':'http://127.0.0.1:11434/api/chat'}[name]
        if self.fixture:return
        if not allow_network:raise ProviderError('network disabled; explicitly authorize network')
        if name!='ollama':
            if not allow_paid:raise ProviderError('cloud calls require explicit cost authorization')
            k=os.environ.get(SECRETS[name]) or (os.environ.get('GOOGLE_API_KEY') if name=='gemini' else None)
            if not k:raise ProviderError(f'credential unavailable: {SECRETS[name]}')
            if name=='openai':self.headers={'Authorization':'Bearer '+k}
            elif name=='anthropic':self.headers={'x-api-key':k,'anthropic-version':'2023-06-01'}
            else:self.headers={'x-goog-api-key':k}
        elif os.environ.get('OLLAMA_NO_CLOUD')!='1':
            # This is a client-side acknowledgement, not verification of the daemon configuration.
            raise ProviderError('require OLLAMA_NO_CLOUD=1 acknowledgement and a locally configured cloud-disabled daemon')
    def initial(self,prompt):
        if self.name=='gemini':return [{'role':'user','parts':[{'text':prompt}]}]
        return [{'role':'user','content':prompt}]
    def request(self,system,history,tools,limit):
        n=self.name
        if n=='openai':
            d={'model':self.model,'instructions':system,'input':history,'max_output_tokens':limit,'store':False,'include':['reasoning.encrypted_content']}
            if tools:d['tools']=[{'type':'function','name':TOOL_NAME,'description':TOOL_DESC,'parameters':TOOL_SCHEMA,'strict':True}];d['parallel_tool_calls']=False
            return d
        if n=='anthropic':
            d={'model':self.model,'system':system,'messages':history,'max_tokens':limit}
            if tools:d['tools']=[{'name':TOOL_NAME,'description':TOOL_DESC,'input_schema':TOOL_SCHEMA}]
            return d
        if n=='gemini':
            d={'systemInstruction':{'parts':[{'text':system}]},'contents':history,'generationConfig':{'maxOutputTokens':limit,'candidateCount':1}}
            if tools:d['tools']=[{'functionDeclarations':[{'name':TOOL_NAME,'description':TOOL_DESC,'parameters':{'type':'OBJECT','properties':{'job_json':{'type':'STRING'}},'required':['job_json']}}]}]
            return d
        d={'model':self.model,'messages':[{'role':'system','content':system}]+history,'stream':False,'options':{'num_predict':limit}}
        if tools:d['tools']=[{'type':'function','function':{'name':TOOL_NAME,'description':TOOL_DESC,'parameters':TOOL_SCHEMA}}]
        return d
    def parse(self,r):
        n=self.name;calls=[];texts=[]
        def add(i,name,args,pid=None):
            if not isinstance(name,str) or not isinstance(i,str) or not i:raise ProviderError('invalid tool name or ID')
            calls.append(Call(i,name,args_obj(args),pid))
        if not isinstance(r,dict) or 'error' in r:raise ProviderError('provider error or malformed response')
        if n=='openai':
            if r.get('status') not in ('completed','incomplete'):raise ProviderError('incomplete/failed provider response status')
            if r.get('status')=='incomplete':raise ProviderError('provider truncated response')
            native=r.get('output',[])
            for i in native:
                if i.get('type')=='function_call':add(i['call_id'],i['name'],i['arguments'])
                if i.get('type')=='message':texts.extend(p['text'] for p in i.get('content',[]) if p.get('type')=='output_text')
        elif n=='anthropic':
            if r.get('stop_reason') not in ('end_turn','tool_use','stop_sequence'):raise ProviderError('provider did not end normally')
            native={'role':'assistant','content':r.get('content',[])}
            for i in native['content']:
                if i.get('type')=='tool_use':add(i['id'],i['name'],i['input'])
                if i.get('type')=='text':texts.append(i['text'])
        elif n=='gemini':
            candidates=r.get('candidates',[])
            if len(candidates)!=1 or candidates[0].get('finishReason') not in ('STOP',None):raise ProviderError('provider blocked/truncated response')
            native=candidates[0]['content']
            for idx,i in enumerate(native.get('parts',[])):
                if 'functionCall' in i:
                    f=i['functionCall'];pid=f.get('id');add(pid or f'gemini-{idx}',f['name'],f.get('args',{}),pid)
                if 'text' in i and not i.get('thought'):texts.append(i['text'])
        else:
            if r.get('done') is not True or r.get('done_reason')=='length':raise ProviderError('local model did not end normally')
            native=r['message']
            if str(native.get('content','')):texts.append(native['content'])
            for idx,i in enumerate(native.get('tool_calls',[])):
                f=i['function'];add(i.get('id') or f'ollama-{idx}',f['name'],f.get('arguments',{}))
        if len({c.id for c in calls})!=len(calls):raise ProviderError('duplicate tool call ID')
        if not texts and not calls:raise ProviderError('empty response')
        return Turn('\n'.join(texts),calls,usage_of(n,r),native,r.get('id') or r.get('responseId'),r.get('model') or r.get('modelVersion'))
    def send(self,system,history,tools,limit,timeout):
        # Raw provider errors may contain private data: do not relay bodies or credentials.
        payload=self.request(system,history,tools,limit)
        raw=self.transport(self.url,payload,self.headers,timeout)
        try:return self.parse(raw)
        except (ProviderError,ValueError,KeyError,TypeError,AttributeError,RecursionError) as e:
            # Even a truncated or malformed answer may carry valid metering.
            try: reported=usage_of(self.name,raw)
            except (ValueError,KeyError,TypeError,AttributeError,RecursionError):reported=None
            raise ProviderError(str(e) if isinstance(e,ProviderError) else f'invalid provider response ({type(e).__name__})',reported) from None
    def continuation(self,history,turn,results):
        if len(results)!=len(turn.calls):raise ProviderError('tool result count mismatch')
        n=self.name
        if n=='openai':return history+turn.native+[{'type':'function_call_output','call_id':c.id,'output':canonical(v)} for c,v in zip(turn.calls,results)]
        if n=='anthropic':return history+[turn.native,{'role':'user','content':[{'type':'tool_result','tool_use_id':c.id,'content':canonical(v),'is_error':v.get('status')=='ERROR'} for c,v in zip(turn.calls,results)]}]
        if n=='gemini':return history+[turn.native,{'role':'user','parts':[{'functionResponse':{'name':c.name,'response':v,**({'id':c.provider_id} if c.provider_id else {})}} for c,v in zip(turn.calls,results)]}]
        return history+[turn.native]+[{'role':'tool','tool_name':c.name,'content':canonical(v)} for c,v in zip(turn.calls,results)]
