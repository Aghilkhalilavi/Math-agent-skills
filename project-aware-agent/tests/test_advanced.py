#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import parse_qs,urlsplit
ROOT=Path(__file__).resolve().parents[1]
class Advanced(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.root=Path(t.name)
    def run_script(self,name,*args,ok=True):
        p=subprocess.run([sys.executable,str(ROOT/'scripts'/name),*map(str,args)],capture_output=True,text=True,timeout=50)
        self.assertEqual(p.returncode,0 if ok else 2,p.stderr);return p.stdout
    def ranked(self,q,*a,ok=True):
        r=self.run_script('ranked_retrieval.py','--root',self.root,q,*a,ok=ok);return json.loads(r) if ok else None
    def test_multiline_rank(self):
        p=self.root/'a.tex';p.write_text('جبر\nخطي\n',encoding='utf8');(self.root/'b.txt').write_text('جبر unrelated\n',encoding='utf8');r=self.ranked('جبر خطی')['matches'];self.assertEqual(r[0]['path'],'a.tex');self.assertEqual(r[0]['matched_terms'],['جبر','خطی']);self.assertEqual(r[0]['sha256'],hashlib.sha256(p.read_bytes()).hexdigest());self.assertEqual(r[0]['text'],'جبر\nخطي')
    def test_pdf_page(self):
        if not shutil.which('pdftotext'): self.skipTest('pdftotext unavailable')
        try: from reportlab.pdfgen import canvas
        except ImportError: self.skipTest('reportlab unavailable')
        p=self.root/'a.pdf';c=canvas.Canvas(str(p));c.drawString(40,700,'alpha');c.showPage();c.drawString(40,700,'unique theorem');c.save();r=self.ranked('unique theorem')['matches'][0];self.assertEqual(r['page'],2)
    def test_ranked_rtl_pdf_hypothesis(self):
        from unittest.mock import patch
        sys.path.insert(0,str(ROOT/'scripts'))
        import ranked_retrieval as rr
        p=self.root/'reversed.pdf';p.write_bytes(b'fixture')
        with patch.object(rr,'load',return_value=[(1,['ربج یطخ'])]):
            h=rr.rank(self.root,'جبر خطی')['matches'][0]
        self.assertEqual(h['match_mode'],'RTL_WORD_REVERSAL_HEURISTIC')
        self.assertTrue(h['verification_required'])
        self.assertEqual(h['text'],'ربج یطخ')
    def test_ranked_does_not_reverse_text_file(self):
        (self.root/'a.txt').write_text('ربج یطخ')
        self.assertEqual(self.ranked('جبر خطی')['matches'],[])
    def test_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'secret.txt';p.write_text('secret');(self.root/'link.txt').symlink_to(p);r=self.ranked('secret');self.assertEqual(r['matches'],[]);self.assertTrue(r['coverage_limited'])
    def test_limits(self):
        for n in ('a','b'): (self.root/(n+'.txt')).write_text('test')
        r=self.ranked('test','--limit','1');self.assertTrue(r['result_limit_reached']);self.assertEqual(r['total_matches'],2);self.assertTrue(self.ranked('test','--max-files','1')['coverage_limited'])
    def test_empty_query(self): self.ranked('!!!',ok=False)
    def test_no_hits(self): self.assertEqual(self.ranked('other')['matches'],[])
    def test_crossref_query(self):
        d=json.loads(self.run_script('scholarly_metadata.py','query','جبر & linear','--rows','3'));self.assertEqual(parse_qs(urlsplit(d['url']).query)['query.bibliographic'],['جبر & linear']);self.assertEqual(d['status'],'QUERY_PREPARED_NOT_EXECUTED')
    def test_openalex_query(self):
        d=json.loads(self.run_script('scholarly_metadata.py','query','linear algebra','--provider','openalex'));self.assertEqual(urlsplit(d['url']).netloc,'api.openalex.org');self.assertEqual(parse_qs(urlsplit(d['url']).query)['search'],['linear algebra'])
    def test_metadata_import(self):
        p=self.root/'crossref.json';p.write_text(json.dumps({'status':'ok','message':{'items':[{'DOI':'10.1234/ABC','title':['Test']},{'DOI':'https://doi.org/10.1234/abc','title':['Duplicate']},{'DOI':'invalid','title':['Invalid']}]}}));d=json.loads(self.run_script('scholarly_metadata.py','import',p));self.assertEqual(len(d['records']),1);self.assertEqual(len(d['skipped']),2);self.assertFalse(d['records'][0]['full_text_reviewed'])
    def test_metadata_failure(self):
        p=self.root/'bad.json';p.write_text('{"status":"failed"}');self.run_script('scholarly_metadata.py','import',p,ok=False)
    def pair(self):
        a=self.root/'a.tex';b=self.root/'b.tex';a.write_text('\\documentclass{article}\n\\begin{document}\nOld sentence.\n\\end{document}\n');b.write_text(a.read_text().replace('Old','New'));return a,b
    def test_diff(self):
        a,b=self.pair();before=(a.read_bytes(),b.read_bytes());r=self.run_script('revision_preview.py','diff',a,b);self.assertIn('-Old sentence.',r);self.assertIn('+New sentence.',r);self.assertEqual(before,(a.read_bytes(),b.read_bytes()))
    def test_latexdiff(self):
        if not shutil.which('latexdiff'): self.skipTest('latexdiff unavailable')
        a,b=self.pair();before=(a.read_bytes(),b.read_bytes());r=self.run_script('revision_preview.py','latexdiff',a,b);self.assertIn('DIFadd',r);self.assertEqual(before,(a.read_bytes(),b.read_bytes()))
    def test_format(self):
        if not shutil.which('latexindent'): self.skipTest('latexindent unavailable')
        a,_=self.pair();before=a.read_bytes();r=self.run_script('revision_preview.py','format',a);self.assertIn('Old sentence.',r);self.assertEqual(a.read_bytes(),before);self.assertFalse((self.root/'indent.log').exists())
    def test_diff_no_newline(self):
        a,b=self.pair();a.write_text("old");b.write_text("new");r=self.run_script("revision_preview.py","diff",a,b);self.assertIn("-old\n\\ No newline at end of file\n+new",r)
    def test_diff_symlink(self):
        a,b=self.pair();c=self.root/'link.tex';c.symlink_to(a);self.run_script('revision_preview.py','diff',c,b,ok=False)
if __name__=='__main__': unittest.main(verbosity=2)
