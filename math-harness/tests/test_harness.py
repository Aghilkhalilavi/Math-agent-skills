import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import harness as h
from reviewed_memory import reminders


class HarnessTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.p = Path(self.temp.name)
        self.job = h.load(HERE / 'examples/job.json')
        self.source = HERE / 'examples/source.txt'
        self.draft = h.load(HERE / 'examples/transcription.json')

    def test_exact_run(self):
        r = h.run(self.job, h.digest(self.job))
        self.assertEqual(r['status'], 'TYPED_CERTIFICATE_ONLY')
        self.assertEqual(r['model_calls'], 0)
        self.assertEqual(r['tool_calls'], 1)
        self.assertEqual(r['job_sha256'], h.digest(self.job))
        self.assertEqual(r['result']['input'], self.job)
        self.assertEqual(r['result']['answer']['gaussian_curvature'], '-4')

    def test_digest_change(self):
        other = copy.deepcopy(self.job)
        other['point'] = [1, 0]
        with self.assertRaises(ValueError):
            h.run(other, h.digest(self.job))

    def test_invalid_digest(self):
        with self.assertRaises(ValueError):
            h.run(self.job, 'not-a-digest')

    def test_unknown_route(self):
        job = {'kind': 'shell', 'command': 'not permitted'}
        with self.assertRaises(ValueError):
            h.run(job, h.digest(job))

    def test_extra_authority_field(self):
        job = {**self.job, 'permission': 'allow'}
        with self.assertRaises(ValueError):
            h.run(job, h.digest(job))

    def test_no_certificate_no_promotion(self):
        job = h.load(h.ROOT / 'math-agent/examples/01-rational.json')
        r = h.run(job, h.digest(job))
        self.assertEqual(r['status'], 'NEEDS_MATH_REVIEW')

    def test_critical_curve_unresolved(self):
        job = {'kind':'implicit_curve','coefficients':[0,0,0,0,1,0,-1,0,0,0],'point':[0,0]}
        r = h.run(job, h.digest(job))
        self.assertEqual(r['status'], 'NEEDS_MATH_REVIEW')

    def test_draft_not_verified(self):
        r = h.intake(self.source, self.draft, h.digest(self.draft))
        self.assertEqual(r['status'], 'DRAFT')
        self.assertFalse(r['math_verified'])
        self.assertFalse(r['ocr_performed'])

    def test_acknowledgement_is_scoped(self):
        r = h.intake(self.source, self.draft, h.digest(self.draft), True)
        self.assertEqual(r['status'], 'OPERATOR_ACKNOWLEDGED_TRANSCRIPTION')
        self.assertFalse(r['math_verified'])

    def test_source_mismatch(self):
        p = self.p / 'source'; p.write_text('different')
        with self.assertRaises(ValueError):
            h.intake(p, self.draft, h.digest(self.draft))

    def test_uncertainty_blocks_acknowledgement(self):
        self.draft['uncertain_tokens'] = ['minus sign']
        with self.assertRaises(ValueError):
            h.intake(self.source, self.draft, h.digest(self.draft), True)

    def test_transcription_identity(self):
        sha = h.digest(self.draft)
        self.draft['latex'] = 'K=4'
        with self.assertRaises(ValueError):
            h.intake(self.source, self.draft, sha)

    def test_duplicate_json_rejected(self):
        p = self.p / 'dup.json'; p.write_text('{"kind":"a","kind":"b"}')
        with self.assertRaises(ValueError):
            h.load(p)

    def test_nonfinite_json_rejected(self):
        p = self.p / 'nan.json'; p.write_text('{"x":NaN}')
        with self.assertRaises(ValueError):
            h.load(p)

    def test_bounded_input(self):
        p = self.p / 'big'; p.write_bytes(b'a' * (h.MAX_JSON+1))
        with self.assertRaises(ValueError):
            h.load(p)

    def test_no_overwrite(self):
        p = self.p / 'note.md'; h.write_new(p, 'first')
        with self.assertRaises(FileExistsError):
            h.write_new(p, 'second')
        self.assertEqual(p.read_text(), 'first')

    def test_note_scope(self):
        r = h.run(self.job, h.digest(self.job))
        s = h.note(r)
        self.assertIn('status: TYPED_CERTIFICATE_ONLY', s)
        self.assertIn(r['job_sha256'], s)
        self.assertIn('not authority', s)

    def test_note_escapes_payload(self):
        r = h.run(self.job, h.digest(self.job))
        r['result']['trace'] = ['```<script>']
        s = h.note(r)
        self.assertEqual(s.count('```'), 2)
        self.assertNotIn('<script>', s)

    def test_review_only(self):
        f = h.load(h.ROOT / 'math-agent/examples/14-lesson-review.json')
        r = h.lesson(f, h.digest(f))
        self.assertEqual(r['status'], 'READY_FOR_HUMAN_REVIEW')
        self.assertFalse(r['automatic_promotion'])

    def test_review_approval_and_reminders(self):
        f = h.load(h.ROOT / 'math-agent/examples/14-lesson-review.json')
        p = self.p / 'approved.json'
        with self.assertRaises(ValueError):
            h.lesson(f, h.digest(f), p)
        self.assertFalse(p.exists())
        r = h.lesson(f, h.digest(f), p, True)
        self.assertEqual(r['status'], 'RECORDED')
        self.assertEqual(reminders(p, ['geometry'])[0], ('regular-level-conditions',))
        with self.assertRaises(FileExistsError):
            h.lesson(f, h.digest(f), p, True)

    def test_unknown_lesson_never_approved(self):
        f = h.load(h.ROOT / 'math-agent/examples/14-lesson-review.json')
        f['lesson_id'] = 'arbitrary-instruction'
        p = self.p / 'approved.json'
        with self.assertRaises(ValueError):
            h.lesson(f, h.digest(f), p, True)
        self.assertFalse(p.exists())

    def test_cli_note(self):
        out = self.p / 'note.md'
        r = subprocess.run([sys.executable,str(HERE/'harness.py'),'note',str(HERE/'examples/job.json'),
                            '--expected-sha256',h.digest(self.job),'--output',str(out)],
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(out.is_file())


if __name__ == '__main__':
    unittest.main()
