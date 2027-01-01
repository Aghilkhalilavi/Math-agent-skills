"""Typed claim-to-tool binding, not natural-language proof or question correspondence."""
from providers import canonical, strict_json

def assess(answer, records, expected_job=None):
    certified=[r for r in records if r.get('result',{}).get('status')=='VERIFIED' and r['result'].get('independent_certificate',{}).get('status')=='CERTIFICATE_VALID']
    if expected_job is not None:certified=[r for r in certified if canonical(r['result'].get('input'))==canonical(expected_job)]
    base={'task_binding':'NOT_REQUESTED' if expected_job is None else 'NO_MATCH','status':'NO_ANSWER' if answer is None else 'UNBOUND_TEXT','disposition':'REVIEW_REQUIRED','certified_tool_count':len(certified),'scope':'Matching typed tool output only; question correspondence and free-form reasoning are unverified.'}
    if answer is None:return base
    try: obj=strict_json(answer,24000)
    except (ValueError,TypeError,RecursionError):return base
    if not isinstance(obj,dict) or 'tool_call_id' not in obj:return base
    if set(obj)!={'tool_call_id','answer'} or not isinstance(obj['tool_call_id'],str):
        return {**base,'status':'INVALID_BINDING','disposition':'BLOCKED'}
    candidates=[r for r in certified if r.get('binding_call_id')==obj['tool_call_id']]
    if len(candidates)!=1:return {**base,'status':'MISSING_OR_AMBIGUOUS_CERTIFICATE','disposition':'BLOCKED'}
    try: matched=canonical(obj['answer'])==canonical(candidates[0]['result']['answer'])
    except (ValueError,TypeError,RecursionError):matched=False
    if not matched:
        return {**base,'status':'TYPED_ANSWER_CONFLICT','disposition':'BLOCKED'}
    return {**base,'status':'TYPED_OUTPUT_MATCH','disposition':'REVIEW_REQUIRED','tool_call_id':obj['tool_call_id'],'task_binding':'OPERATOR_TYPED_JOB_MATCH' if expected_job is not None else 'NOT_REQUESTED'}
