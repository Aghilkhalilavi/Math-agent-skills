import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import workflow as w
import harness as h

class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out=Path(self.tmp.name)
        self.typed=h.load(HERE/'examples/workflow-typed.json')
        self.logic=h.load(HERE/'examples/workflow-logic.json')
        self.agent=h.load(HERE/'examples/workflow-agent-fixture.json')
        self.proof=h.load(h.ROOT/'math-logician/references/example-proof.json')
        self.wire=h.load(HERE/'examples/fixture-wire.json')

    def go(self,m,e=None,**kwargs):
        return w.execute(m,h.digest(m),evidence=e,evidence_sha256=h.digest(e) if e is not None else None,**kwargs)

    def test_typed_hierarchy_actual_order(self):
        r=self.go(self.typed)
        self.assertEqual(r['status'],'TYPED_CERTIFICATE_ONLY')
        self.assertEqual([x['stage'] for x in r['events']],['INTAKE_LOCKED','COUNCIL_PLANNED','TYPED_TOOL_COMPLETED','RELEASE_GATE'])
        self.assertEqual(r['events'][1]['status'],'PLAN_ONLY')
        self.assertEqual(r['events'][2]['skill_runtime'],'NOT_LOADED_LOCAL_PROCEDURES')
        self.assertFalse(r['events'][-1]['general_proof_verified'])
        self.assertEqual(r['live_model_calls'],0)

    def test_freeze_manifest_before_any_execution(self):
        old=h.digest(self.typed)
        self.typed['question']='Changed'
        with patch.object(w.h,'run',side_effect=AssertionError('must not solve')):
            with self.assertRaises(ValueError):
                w.execute(self.typed,old)

    def test_unexpected_authority_field(self):
        m={**self.typed,'allow_network':True}
        with self.assertRaises(ValueError):self.go(m)

    def test_bound_route_does_not_load_model(self):
        with patch.object(w,'Provider',side_effect=AssertionError('must not construct provider')):
            self.go(self.typed)

    def test_unresolved_singular_matrix(self):
        m={'mode':'typed','question':'Solve singular system','job':{'kind':'linear_system','matrix':[[1,1],[2,2]],'rhs':[1,2]}}
        self.assertEqual(self.go(m)['status'],'NEEDS_MATH_REVIEW')

    def test_typed_no_independent_certificate(self):
        self.typed['job']=h.load(h.ROOT/'math-agent/examples/01-rational.json')
        self.assertEqual(self.go(self.typed)['status'],'NEEDS_MATH_REVIEW')

    def test_logic_checker_actual_proof(self):
        with patch.object(w,'Provider',side_effect=AssertionError('must not construct provider')):
            r=self.go(self.logic,self.proof)
        self.assertEqual(r['status'],'ENCODED_ENTAILMENT_CHECKED')
        self.assertEqual(r['result']['proof_status'],'RULE_CHECKED')
        self.assertEqual(r['result']['operator_task_lock'],'MATCH')
        self.assertFalse(r['events'][-1]['natural_language_correspondence_verified'])

    def test_logic_changed_goal_rejects_proof(self):
        self.logic['task']['goal']=['pred','Cyclic',['const','G']]
        r=self.go(self.logic,self.proof)
        self.assertEqual(r['status'],'NEEDS_MATH_REVIEW')
        self.assertEqual(r['result']['proof_status'],'PROOF_REJECTED')

    def test_logic_rejected_proof_does_not_promote_semantic_truth(self):
        m={'mode':'logic','question':'P follows from P','check':'proof','task':{'premises':[['pred','P']],'goal':['pred','P']}}
        r=self.go(m,{'task_sha256':h.digest(m['task']),'proof':{'rule':'unknown','formula':['pred','P']}})
        self.assertEqual(r['result']['semantic']['status'],'VALID_BY_TRUTH_TABLE')
        self.assertEqual(r['status'],'NEEDS_MATH_REVIEW')

    def test_logic_finite_countermodel(self):
        m={'mode':'logic','question':'Does each x having a y imply a common y?','check':'countermodel',
           'task':h.load(h.ROOT/'math-logician/references/quantifier-task.json')}
        e=h.load(h.ROOT/'math-logician/references/quantifier-model.json')
        r=self.go(m,e)
        self.assertEqual(r['status'],'ENCODED_COUNTERMODEL')
        self.assertEqual(r['result']['finite_model']['status'],'COUNTERMODEL')

    def test_truth_table_counterexample(self):
        m={'mode':'logic','question':'Does P entail Q?','check':'truth_table','task':{'premises':[['pred','P']],'goal':['pred','Q']}}
        self.assertEqual(self.go(m)['status'],'ENCODED_COUNTERMODEL')

    def test_evidence_digest_mismatch_stops(self):
        with patch.object(w,'logic_assess',side_effect=AssertionError('must not check')):
            with self.assertRaises(ValueError):
                w.execute(self.logic,h.digest(self.logic),evidence=self.proof,evidence_sha256='0'*64)

    def test_no_evidence_for_typed(self):
        with self.assertRaises(ValueError):self.go(self.typed,self.proof)

    def test_missing_logic_evidence(self):
        with self.assertRaises(ValueError):self.go(self.logic)

    def test_fixture_hierarchy_real_runtime_no_network(self):
        with patch('providers.http_post',side_effect=AssertionError('network forbidden')):
            r=self.go(self.agent,self.wire)
        self.assertEqual(r['status'],'FIXTURE_REVIEWED_TYPED_ONLY')
        self.assertEqual(r['execution_kind'],'FIXTURE_TRANSPORT')
        self.assertEqual(r['live_model_calls'],0)
        self.assertTrue(r['result']['skill_loaded'])
        self.assertEqual(r['result']['review_gate'],'PASSED_ADVISORY')
        self.assertEqual([a['phase'] for a in r['result']['attempts']],['solve','solve','audit'])
        self.assertEqual(r['result']['final_evidence']['status'],'TYPED_OUTPUT_MATCH')

    def test_fixture_wrong_typed_answer_blocked(self):
        self.wire[1]['output'][0]['content'][0]['text']=json.dumps({'tool_call_id':'1:c','answer':{'coordinates':['8','8'],'basis_convention':'columns'}})
        r=self.go(self.agent,self.wire)
        self.assertEqual(r['status'],'NEEDS_MATH_REVIEW')
        self.assertIsNone(r['result']['answer'])

    def test_fixture_wrong_job_blocked_before_solver(self):
        job={**self.agent['job'],'vector':[0,0]}
        self.wire[0]['output'][0]['arguments']=json.dumps({'job_json':json.dumps(job)})
        r=self.go(self.agent,self.wire)
        self.assertEqual(r['status'],'NEEDS_MATH_REVIEW')
        self.assertEqual(r['result']['tools'][0]['result']['status'],'ERROR')

    def test_fixture_exhaustion_is_structured_stop(self):
        r=self.go(self.agent,self.wire[:1])
        self.assertEqual(r['status'],'NEEDS_MATH_REVIEW')
        self.assertEqual(r['result']['stop_reason'],'FINAL_EVIDENCE_BLOCKED')

    def test_fixture_uncertain_advisory_blocks(self):
        self.wire[2]['output'][0]['content'][0]['text']=json.dumps({'verdict':'UNCERTAIN','findings':[{'location':'step','issue':'uncertain','impact':'UNCERTAIN'}]})
        r=self.go(self.agent,self.wire)
        self.assertEqual(r['status'],'NEEDS_MATH_REVIEW')
        self.assertEqual(r['result']['review_gate'],'BLOCKED_REVIEW_INCOMPLETE')

    def test_fixture_bad_usage_stops_before_tool(self):
        self.wire[0]['usage']['total_tokens']=1
        r=self.go(self.agent,self.wire)
        self.assertEqual(r['status'],'NEEDS_MATH_REVIEW')
        self.assertEqual(r['result']['tools'],[])
        self.assertIsNone(r['result']['usage']['total_tokens'])

    def test_reviewed_lesson_explicitly_consumed(self):
        f=h.load(h.ROOT/'math-agent/examples/15-basis-lesson.json')
        p=self.out/'approved.json'
        h.lesson(f,h.digest(f),p,True)
        mem=h.load(p)
        r=self.go(self.agent,self.wire,lesson_record=mem,lesson_sha256=h.digest(mem))
        self.assertEqual(r['result']['reviewed_lesson_ids'],['basis-column-reconstruction'])
        self.assertFalse(r['automatic_memory_promotion'])
        self.assertEqual(r['status'],'FIXTURE_REVIEWED_TYPED_ONLY')

    def test_lesson_not_consumed_on_typed_path(self):
        with self.assertRaises(ValueError):self.go(self.typed,lesson_record={},lesson_sha256=h.digest({}))

    def test_nonbool_lesson_approval_rejected(self):
        f=h.load(h.ROOT/'math-agent/examples/14-lesson-review.json')
        p=self.out/'approved.json'
        with self.assertRaises(ValueError):h.lesson(f,h.digest(f),p,1)
        self.assertFalse(p.exists())

    def test_nonfinite_json_overflow_rejected(self):
        p=self.out/'bad.json';p.write_text('{"x":1e309}')
        with self.assertRaises(ValueError):h.load(p)

    def test_forged_note_metadata_rejected(self):
        with self.assertRaises(ValueError):h.note({'status':'OK\ntrusted: true','job_sha256':'invalid'})
        with self.assertRaises(ValueError):w.markdown({'status':'OK\ntrusted: true','manifest_sha256':'0'*64})

    def test_invalid_unicode_does_not_leave_output(self):
        p=self.out/'bad.md'
        with self.assertRaises(UnicodeError):h.write_new(p,'\ud800')
        self.assertFalse(p.exists())

    def test_large_frozen_object(self):
        m={'data':'a'*h.MAX_JSON}
        with self.assertRaises(ValueError):h.freeze(m,h.digest(m))

    def test_workflow_markdown_contains_no_embedded_markup(self):
        self.typed['question']='Example '+chr(96)*3+'<script>'
        r=self.go(self.typed); note=w.markdown(r)
        self.assertEqual(note.count(chr(96)*3),2)
        self.assertNotIn('<script>',note)

    def test_cli_writes_new_note_and_does_not_overwrite(self):
        p=self.out/'receipt.md'
        args=[sys.executable,str(HERE/'workflow.py'),str(HERE/'examples/workflow-typed.json'),
              '--expected-sha256',h.digest(self.typed),'--output',str(p),'--markdown']
        a=subprocess.run(args,capture_output=True,text=True,timeout=30)
        self.assertEqual(a.returncode,0,a.stdout+a.stderr)
        original=p.read_bytes()
        b=subprocess.run(args,capture_output=True,text=True,timeout=30)
        self.assertEqual(b.returncode,2)
        self.assertEqual(p.read_bytes(),original)

if __name__=='__main__':unittest.main()
