#!/usr/bin/env python3
"""Bounded multi-provider math loop. No eval, automatic paid fallback, or autonomous skill modification."""
from __future__ import annotations
import argparse, hashlib, json, time, sys
from dataclasses import dataclass
from pathlib import Path
from providers import Provider, ProviderError, PROVIDERS, TOOL_NAME, strict_json, canonical
from math_agent import solve, ROUTES, load_json
from final_evidence import assess

ROOT=Path(__file__).resolve().parent.parent/'project-aware-agent'/'references'
CONDITIONS=('model','model_skill','agent','agent_skill')
BASE='Solve the user mathematical question. State assumptions, distinguish proven results from unknowns, and be concise. Respect the requested answer format. Do not invent tool outputs. This API loop has no document, network-search, file-editing or Lean tool. For unavailable input/evidence, report the limitation; do not claim book audit or source retrieval.'
ROUTE_CONTRACT='''Authorized tool solve_math(job_json) accepts ONLY these exact keys with kind; integers unless stated. Do not fabricate extra fields. Use an appropriate route, check input matches the question, inspect certificate scope, and stop if unsupported.
rational_equation: numerator, denominator descending integer coefficients (1..3), rhs integer; radical_equation: b,c,d for sqrt(x+b)=cx+d; range_reciprocal: k positive for x^2+k/x^2; parameter_multiple: k for ax=ka; nonadjacent_subsets: n,k; prime_conjecture: coefficients,limit; change_basis: basis (columns),vector; linear_system: matrix (square rows),rhs; polynomial_integral: coefficients descending; implicit_curve and graph_geometry: coefficients (ten in order x^3,x^2y,xy^2,y^3,x^2,xy,y^2,x,y,1),point [x,y]. Geometry coordinates integer, bounded ±1000. No arbitrary Python, shell, or Lean source. Tool results are evidence, not proof of informal statement. If critical or unresolved, explain the missing theorem/argument. If final response conflicts with tool output, do not claim verification.'''
from skill_router import DOMAINS, select, render, read_role
from proof_review import AUDIT_BASE, REPAIR_BASE, parse_review, request_payload
from reviewed_memory import reminders
from council import plan as council_plan, skeptical_text
VERSION='3.3.0'
BINDING_CONTRACT = ('For the final answer return exactly JSON with tool_call_id (the exact '
                    'binding_call_id shown in the tool result) and answer; answer must be the '
                    'full typed certified tool output answer. If no certified result fits, state '
                    'unresolved instead. This does not certify correspondence to the user question.')
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def route_domain(prompt,domain='auto'):
    return select(prompt,domain).primary
def skill_text(domain):
    return render(select('',domain))

@dataclass(frozen=True)
class Budget:
    max_calls:int=4
    max_tools:int=5
    max_total_tokens:int=8192
    max_output_tokens:int=1024
    seconds:float=60
    def __post_init__(self):
        for v,lo,hi in [(self.max_calls,1,16),(self.max_tools,0,24),(self.max_total_tokens,64,200_000),(self.max_output_tokens,16,32768)]:
            if type(v) is not int or not lo<=v<=hi:raise ValueError('invalid budget bound')
        if self.max_output_tokens>self.max_total_tokens or type(self.seconds) not in (int,float) or not 1<=self.seconds<=600:raise ValueError('invalid output or time budget')

def dispatch(arguments):
    if not isinstance(arguments,dict) or set(arguments)!={'job_json'}:return {'status':'ERROR','answer':None,'error':'expected exactly job_json'}
    try:
        job=strict_json(arguments['job_json']);out=solve(job)
        if len(canonical(out))>24000:return {'status':'ERROR','answer':None,'error':'bounded output exceeded'}
        return out
    except (ValueError,TypeError,ArithmeticError,OSError,RecursionError) as e:
        # Do not echo arbitrary model input or paths in errors.
        return {'status':'ERROR','answer':None,'error':type(e).__name__+': invalid or failed typed job'}

def experience_failures(path,prompt):
    # Explicit, same-question replay only. Never load prior model prose or promote a rule.
    if path.stat().st_size>2_000_000:raise ValueError('experience record too large')
    data=json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data,dict) or data.get('version') not in ('3.0.0','3.1.0','3.2.0',VERSION) or data.get('question_sha256')!=sha(prompt):raise ValueError('experience requires matching question and version')
    records=data.get('tools',[])
    if not isinstance(records,list) or len(records)>24:raise ValueError('invalid experience tool list')
    # Old versions and generic errors are diagnostic only. Never blacklist a
    # possibly repaired/transient failure. Replay only still-unsupported routes.
    if data['version']!=VERSION:return set()
    import re
    return {r['request_sha256'] for r in records if isinstance(r,dict) and r.get('tool')==TOOL_NAME and isinstance(r.get('result'),dict) and r['result'].get('status')=='UNSUPPORTED' and isinstance(r['result'].get('kind'),str) and r['result']['kind'] not in ROUTES and isinstance(r.get('request_sha256'),str) and re.fullmatch(r'[a-f0-9]{64}',r['request_sha256'])}

def run(provider,prompt,condition='agent_skill',domain='auto',budget=Budget(),known_failed=(),lesson_store=None,proof_review=False,require_binding=False,*,trusted_job=None,require_proof_review=False,council=False,reviewer=None):
    if condition not in CONDITIONS or not isinstance(prompt,str) or not 1<=len(prompt.strip())<=12000:raise ValueError('invalid condition or question')
    selection=select(prompt,domain);domain=selection.primary;is_agent=condition in ('agent','agent_skill');with_skill=condition in ('model_skill','agent_skill')
    if type(require_binding) is not bool or (require_binding and not is_agent):raise ValueError('typed binding requires an agent condition')
    if type(proof_review) is not bool or (proof_review and not is_agent):raise ValueError('proof review requires an agent condition')
    if type(require_proof_review) is not bool or (require_proof_review and not is_agent):raise ValueError('required review requires an agent condition')
    if type(council) is not bool or (council and condition!='agent_skill'):
        raise ValueError('council requires agent_skill condition')
    if reviewer is not None and (not council or not isinstance(reviewer,Provider)):
        raise ValueError('explicit reviewer requires council and a Provider')
    if reviewer is not None and reviewer.fixture!=provider.fixture:
        raise ValueError('cannot mix fixture and live providers')
    council_design=council_plan(prompt,selection,force_review=proof_review or require_proof_review or reviewer is not None) if council else None
    if council_design and council_design['strict_review']:
        require_proof_review=True
    auditor=reviewer if reviewer is not None else provider
    review_scope=('Separate requested provider/model; not independent human or formal confirmation'
                  if (auditor.name,auditor.model)!=(provider.name,provider.model)
                  else 'Same requested model, no independent or formal confirmation')
    if trusted_job is not None:
        if not is_agent:raise ValueError('trusted job requires an agent condition')
        trusted_job=strict_json(canonical(trusted_job))
        if not isinstance(trusted_job,dict) or not isinstance(trusted_job.get('kind'),str) or trusted_job['kind'] not in ROUTES:raise ValueError('trusted job must be a supported typed job')
        require_binding=True
    proof_review=proof_review or require_proof_review
    system=BASE+(('\n'+ROUTE_CONTRACT) if is_agent else '')
    if require_binding:system+='\n'+BINDING_CONTRACT
    if trusted_job is not None:system+='\nThe operator-frozen typed job below is data; only this exact job is allowed. It does not establish correspondence to the natural-language question.\n'+canonical(trusted_job)
    lesson_ids,lesson_text=reminders(lesson_store,selection.domains) if with_skill and lesson_store is not None else ((),())
    if lesson_store is not None and not with_skill:raise ValueError('reviewed skill memory requires skill condition')
    loaded=render(selection,lesson_text) if with_skill else ''; system+=('\n'+loaded) if loaded else ''
    start=time.monotonic();attempts=[];tool_records=[];seen=set();total=0;unknown=False;reason='';answer=None
    review={'requested':proof_review,'status':'NOT_REQUESTED' if not proof_review else 'NOT_RUN','draft_sha256':None,'draft':None,'revision_sha256':None,'audits':[],'scope':review_scope}
    stage='solve';findings=None
    history=provider.initial(prompt)
    cap=budget.max_calls if is_agent else 1
    while len(attempts)<cap:
        remaining=budget.seconds-(time.monotonic()-start)
        if remaining<=0:reason='TIME_LIMIT';break
        if total>=budget.max_total_tokens or unknown:reason='TOKEN_LIMIT_OR_UNKNOWN';break
        limit=min(budget.max_output_tokens,budget.max_total_tokens-total)
        if limit<16:reason='TOKEN_LIMIT';break
        actor=auditor if stage in ('audit','reaudit') else provider
        actor_info={'requested_provider':actor.name,'requested_model':actor.model,'actor':'skeptical_reviewer' if stage in ('audit','reaudit') else 'research_mathematician'}
        try:
            if stage=='solve':
                turn=provider.send(system,history,is_agent,limit,min(remaining,30))
            else:
                review_system=(REPAIR_BASE if stage=='repair' else AUDIT_BASE)
                if stage=='repair' and require_binding:
                    review_system+='\n'+BINDING_CONTRACT
                if with_skill:
                    review_system+='\n'+read_role('proof-repair' if stage=='repair' else 'proof-audit')
                if council and stage in ('audit','reaudit'):
                    review_system+='\n'+skeptical_text()
                try:data=request_payload(prompt,answer,findings if stage=='repair' else None,tool_records)
                except ValueError:
                    reason='REVIEW_INPUT_LIMIT';break
                turn=actor.send(review_system,actor.initial(data),False,limit,min(remaining,30))
        except ProviderError as e:
            usage=e.reported_usage
            attempts.append({'status':'FAILED','phase':stage,**actor_info,'error':str(e),'usage':usage.record() if usage is not None else None})
            if usage is None or usage.total_tokens is None:unknown=True
            else:total+=usage.total_tokens
            reason='PROVIDER_FAILURE';break
        u=turn.usage.record();attempts.append({'status':'RETURNED','phase':stage,**actor_info,'response_id':turn.response_id,'model_reported':turn.model_reported,'usage':u,'tool_calls':len(turn.calls)})
        if turn.usage.total_tokens is None:unknown=True
        else:total+=turn.usage.total_tokens
        # A provider may exceed the *post-call* cumulative token budget; never start another call.
        if time.monotonic()-start>budget.seconds:reason='TIME_LIMIT_AFTER_CALL';break
        if total>budget.max_total_tokens:reason='TOKEN_LIMIT_AFTER_CALL';break
        if stage!='solve':
            if turn.calls:
                review['status']='UNEXPECTED_TOOL_REQUEST';reason='REVIEW_TOOL_REQUEST';break
            if unknown:
                review['status']='USAGE_UNKNOWN';reason='USAGE_UNKNOWN';break
            if stage=='repair':
                if not turn.text.strip() or len(turn.text)>24000:
                    review['status']='INVALID_REVISION';reason='INVALID_REVISION';break
                answer=turn.text;review['revision_sha256']=sha(answer)
                review['status']='REPAIRED_NOT_REAUDITED';stage='reaudit';continue
            try:
                audit=parse_review(turn.text)
            except (ValueError,TypeError,RecursionError):
                review['status']='INVALID_AUDIT' if stage=='audit' else 'INVALID_REAUDIT'
                reason=review['status'];break
            review['audits'].append({'phase':stage,'candidate_sha256':sha(answer),**audit})
            verdict=audit['verdict']
            if verdict=='ISSUES_FOUND' and stage=='audit':
                review['status']='ISSUES_FOUND_UNREPAIRED';findings=audit['findings'];stage='repair';continue
            review['status']=('REVISED_' if stage=='reaudit' else '')+verdict
            reason='PROOF_REVIEW_FINISHED';break
        if not turn.calls:
            if not turn.text.strip():
                reason='EMPTY_MODEL_ANSWER';break
            answer=turn.text
            if not proof_review or unknown:
                if proof_review:review['status']='USAGE_UNKNOWN'
                reason='MODEL_ANSWER' if not unknown else 'MODEL_ANSWER_USAGE_UNKNOWN';break
            review['draft_sha256']=sha(answer);review['draft']=answer if len(answer)<=24000 else None;review['status']='DRAFT_NOT_AUDITED';stage='audit';continue
        if not is_agent:reason='UNEXPECTED_TOOL_REQUEST';break
        if unknown:reason='USAGE_UNKNOWN';break
        if len(attempts)>=cap:reason='CALL_LIMIT';break
        if len(tool_records)+len(turn.calls)>budget.max_tools:reason='TOOL_LIMIT';break
        results=[]
        for c in turn.calls:
            if time.monotonic()-start>budget.seconds:reason='TIME_LIMIT';break
            try: normalized=strict_json(c.arguments['job_json']) if set(c.arguments)=={'job_json'} else c.arguments
            except (ValueError,TypeError,RecursionError):normalized=c.arguments
            key=sha({'name':c.name,'arguments':normalized})
            if key in seen:out={'status':'ERROR','answer':None,'error':'exact duplicate tool request; revise strategy'}
            elif key in known_failed:out={'status':'ERROR','answer':None,'error':'same-question failed route in explicitly supplied history; revise strategy'}
            elif c.name!=TOOL_NAME:out={'status':'ERROR','answer':None,'error':'tool not allowlisted'}
            elif trusted_job is not None and (set(c.arguments)!={'job_json'} or canonical(normalized)!=canonical(trusted_job)):out={'status':'ERROR','answer':None,'error':'operator-frozen typed job mismatch'}
            else:out=dispatch(c.arguments)
            binding_id=f'{len(attempts)}:{c.id}'
            seen.add(key);tool_records.append({'call_id':c.id,'binding_call_id':binding_id,'tool':c.name,'request_sha256':key,'result':out});results.append({**out,'binding_call_id':binding_id})
        if len(results)!=len(turn.calls):break
        history=provider.continuation(history,turn,results)
    if not reason:reason='CALL_LIMIT'
    evidence=assess(answer,tool_records,trusted_job)
    blocked=evidence['disposition']=='BLOCKED' or (require_binding and evidence['status']!='TYPED_OUTPUT_MATCH')
    if blocked:
        evidence['disposition']='BLOCKED'
        reason='FINAL_EVIDENCE_BLOCKED'
    latest=review['audits'][-1] if review['audits'] else None
    clear=bool(latest and answer is not None and latest['verdict']=='NO_ISSUE_FOUND' and latest['candidate_sha256']==sha(answer))
    material=any(f['impact']=='MATERIAL' for a in review['audits'] for f in a['findings'])
    gate='PASSED_ADVISORY' if clear else 'BLOCKED_MATERIAL_FINDING' if material else 'BLOCKED_REVIEW_INCOMPLETE' if require_proof_review else 'ADVISORY_INCOMPLETE' if proof_review else 'NOT_REQUESTED'
    review_blocked=gate.startswith('BLOCKED_')
    blocked=blocked or review_blocked
    if council_design is not None:
        council_design['status']='ROUTED_NOT_SEVEN_AGENTS'
        council_design['reviewer_requested']={'provider':auditor.name,'model':auditor.model,'scope':review_scope}
        council_design['model_calls_by_actor']={role:sum(a['actor']==role for a in attempts) for role in ('research_mathematician','skeptical_reviewer')}
        council_design['formal_checker']='NOT_RUN_BY_PROVIDER_LOOP'
    return {'council':council_design,'review_gate':gate,'trusted_job_sha256':sha(trusted_job) if trusted_job is not None else None,'version':VERSION,'provider':provider.name,'model_requested':provider.model,'execution_kind':'FIXTURE_TRANSPORT' if provider.fixture else 'LIVE_PROVIDER','condition':condition,'domain':domain,'selected_domains':list(selection.domains) if with_skill else [],'selected_skills':list(selection.roles) if with_skill else [],'supplemental_skills':list(selection.supplements) if with_skill else [],'proof_review':review,'reviewed_lesson_ids':list(lesson_ids),'question_sha256':sha(prompt),'skill_loaded':with_skill,'skill_sha256':sha(loaded) if loaded else None,'skill_characters':len(loaded),'prior_failed_route_count':len(known_failed),'status':'STOPPED' if blocked or answer is None else 'ANSWER_UNVERIFIED','stop_reason':reason,'answer':None if blocked else answer,'blocked_candidate':answer if blocked else None,'final_evidence':evidence,'attempts':attempts,'tools':tool_records,'usage':{'status':'PROVIDER_REPORTED' if not unknown and attempts and not provider.fixture else 'FIXTURE' if provider.fixture else 'UNKNOWN','total_tokens':None if unknown or not attempts else total,'actual_billed_cost_usd':None},'elapsed_seconds':round(time.monotonic()-start,6),'scope':'Model prose is not independently verified. Tool outputs retain their own scoped status. Cumulative token and elapsed limits are checked after calls; a last call may overshoot. No autonomous learning or paid fallback; reviewed lesson reminders are explicit. Selected procedures are instructions, not proof or separate agents.'}

def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    # Separate local logic adjudication before any provider construction.
    if argv and argv[0]=='logic':
        from logic_review import main as logic_main
        return logic_main(argv[1:])
    if argv and argv[0]=='council-plan':
        from council import main as council_main
        return council_main(argv[1:])
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('question');p.add_argument('--provider',choices=PROVIDERS,required=True);p.add_argument('--model',required=True);p.add_argument('--condition',choices=CONDITIONS,default='agent_skill');p.add_argument('--domain',choices=['auto','general',*DOMAINS],default='auto');p.add_argument('--allow-network',action='store_true');p.add_argument('--allow-paid',action='store_true');p.add_argument('--max-calls',type=int,default=4);p.add_argument('--max-tools',type=int,default=5);p.add_argument('--max-tokens',type=int,default=8192);p.add_argument('--max-output-tokens',type=int,default=1024);p.add_argument('--seconds',type=float,default=60);p.add_argument('--output',type=Path);p.add_argument('--experience',type=Path,help='explicit prior 3.x result for the same question');p.add_argument('--lesson-store',type=Path,help='explicit approved fixed-rule memory');p.add_argument('--proof-review',action='store_true',help='within same call/token/time budget: critique, at most one repair and re-audit');p.add_argument('--require-binding',action='store_true',help='fail closed unless final full typed answer matches a certified tool call; still unverified correspondence');p.add_argument('--trusted-job',type=Path,help='caller-frozen typed job JSON; implies require-binding');p.add_argument('--require-proof-review',action='store_true',help='block release unless same-model critique completed without findings');p.add_argument('--council',action='store_true',help='opt-in seven-role plan with strict skeptical review for noncompact tasks');p.add_argument('--reviewer-provider',choices=PROVIDERS,help='explicit separate review provider, requires council');p.add_argument('--reviewer-model',help='explicit review model, requires council');args=p.parse_args(argv)
    try:
        trusted=load_json(args.trusted_job) if args.trusted_job else None
        if args.trusted_job and trusted is None:raise ValueError('trusted job cannot be null')
        if bool(args.reviewer_provider)!=bool(args.reviewer_model) or (args.reviewer_provider and not args.council):raise ValueError('reviewer requires council and both provider and model')
        if args.council and args.condition!='agent_skill':raise ValueError('council requires agent_skill condition')
        reviewer=Provider(args.reviewer_provider,args.reviewer_model,allow_network=args.allow_network,allow_paid=args.allow_paid) if args.reviewer_provider else None
        provider=Provider(args.provider,args.model,allow_network=args.allow_network,allow_paid=args.allow_paid); b=Budget(args.max_calls,args.max_tools,args.max_tokens,args.max_output_tokens,args.seconds);r=run(provider,args.question,args.condition,args.domain,b,experience_failures(args.experience,args.question) if args.experience else (),args.lesson_store,args.proof_review,args.require_binding,trusted_job=trusted,require_proof_review=args.require_proof_review,council=args.council,reviewer=reviewer)
        # Explicit output path only, no overwrite or hidden persistence. Raw result may contain private math; review before sharing.
        result=json.dumps(r,ensure_ascii=False,indent=2,allow_nan=False)
        if args.output:
            with args.output.open('x',encoding='utf-8') as f:f.write(result+'\n')
        print(result);return 0 if r['status']=='ANSWER_UNVERIFIED' else 3
    except (ProviderError,ValueError,OSError,TypeError) as e:print(json.dumps({'status':'NOT_RUN','error':str(e)},ensure_ascii=False));return 2
if __name__=='__main__':sys.exit(main())
