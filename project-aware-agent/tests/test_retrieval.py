#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1]/'scripts/retrieve_content.py'

class Retrieval(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.f = self.root/'notes.tex'
        self.f.write_text('First line\nLinear Algebra\nجبر خطي و كاربرد\nمی‌رود\nLast line\n',encoding='utf-8')
    def run_cli(self,*args):
        return subprocess.run([sys.executable,str(SCRIPT),'--root',str(self.root),*args],capture_output=True,text=True,timeout=40)
    def data(self,*args):
        p=self.run_cli(*args); self.assertEqual(p.returncode,0,p.stderr); return json.loads(p.stdout)
    def test_search_english(self):
        m=self.data('search','linear algebra')['matches']; self.assertEqual([(x['path'],x['line']) for x in m],[('notes.tex',2)])
    def test_search_persian(self):
        m=self.data('search','جبر خطی کاربرد')['matches']; self.assertEqual(m[0]['line'],3); self.assertIn('خطي',m[0]['text'])
    def test_halfspace(self):
        self.assertEqual(self.data('search','می رود','--phrase')['matches'][0]['line'],4)
    def test_rtl_pdf_word_reversal_heuristic(self):
        import runpy
        m=runpy.run_path(str(SCRIPT))
        self.assertIn('پیشگفتار',m['rtl_word_candidate']('\u202bراتفگشیپ\u202c'))
        self.assertIn('جبر خطی',m['rtl_word_candidate']('ربج یطخ'))
    def test_pdf_direction_marks_in_search(self):
        self.f.write_text('جبر\u200f خطی\n',encoding='utf-8')
        self.assertEqual(self.data('search','جبر خطی','--phrase')['matches'][0]['line'],1)
    def test_read_range_and_immutability(self):
        before=hashlib.sha256(self.f.read_bytes()).digest(); d=self.data('read','notes.tex','--start','2','--end','3'); self.assertEqual([x['line'] for x in d['lines']],[2,3]); self.assertEqual(before,hashlib.sha256(self.f.read_bytes()).digest())
    def test_invalid_ranges(self):
        for args in [('read','notes.tex','--start','5','--end','2'),('read','notes.tex','--start','6','--end','8'),('read','notes.tex','--page','1')]:
            self.assertEqual(self.run_cli(*args).returncode,2)
    def test_escape_and_symlink(self):
        with tempfile.TemporaryDirectory() as out:
            p=Path(out)/'secret.txt';p.write_text('secret match'); (self.root/'link.txt').symlink_to(p)
            self.assertEqual(self.run_cli('read','link.txt').returncode,2); self.assertEqual(self.run_cli('read',str(p)).returncode,2); self.assertEqual(self.run_cli('read','../secret.txt').returncode,2)
            d=self.data('search','secret'); self.assertFalse(d['matches']); self.assertTrue(d['coverage_limited'])
    def test_no_hits(self):
        self.assertEqual(self.data('search','unmatched')['matches'],[])
    def test_limit(self):
        (self.root/'other.txt').write_text('Linear algebra\n'); d=self.data('search','linear','--limit','1'); self.assertEqual(len(d['matches']),1); self.assertTrue(d['coverage_limited'])
    def test_bad_encoding(self):
        (self.root/'invalid.txt').write_bytes(b'\xff'); d=self.data('search','linear'); self.assertTrue(d['skipped']); self.assertTrue(d['coverage_limited'])
    def test_pdf_page(self):
        if not shutil.which('pdftotext'): self.skipTest('pdftotext unavailable')
        try: from reportlab.pdfgen import canvas
        except ImportError: self.skipTest('reportlab unavailable for fixture')
        pdf=self.root/'book.pdf'; c=canvas.Canvas(str(pdf)); c.drawString(40,700,'Page one'); c.showPage(); c.drawString(40,700,'Unique theorem on second page'); c.save()
        m=self.data('search','unique theorem')['matches'][0]; self.assertEqual(m['page'],2)
        d=self.data('read','book.pdf','--page','2','--start',str(m['line']),'--end',str(m['line'])); self.assertIn('Unique theorem',d['lines'][0]['text']); self.assertEqual(self.run_cli('read','book.pdf').returncode,2)
    def test_invalid_pdf(self):
        (self.root/'broken.pdf').write_bytes(b'not pdf'); self.assertEqual(self.run_cli('read','broken.pdf','--page','1').returncode,2)

if __name__=='__main__': unittest.main(verbosity=2)
