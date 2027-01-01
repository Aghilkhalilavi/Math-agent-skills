#!/usr/bin/env python3
"""Focused regressions for the portable Skill, using disposable fixtures."""
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(os.environ.get('SKILL_TEST_ROOT', Path(__file__).resolve().parents[1])).resolve()
S = ROOT / 'scripts'

class Regression(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.p = Path(self.tmp.name)
        self.main = self.p / 'main.tex'
        self.main.write_text('\\documentclass{article}\n\\begin{document}\nHello.\n\\end{document}\n')

    def run_tool(self, name, *args, cwd=None, env=None):
        executable = 'bash' if name.endswith('.sh') else sys.executable
        return subprocess.run([executable, str(S / name), *map(str,args)], cwd=cwd or self.p, env=env, capture_output=True, text=True, timeout=30)

    @unittest.skipUnless(shutil.which('chktex'), 'ChkTeX unavailable')
    def test_lint_absolute(self):
        x = self.run_tool('lint.sh', self.main, self.p/'lint.txt')
        self.assertEqual(x.returncode, 0, x.stderr)

    @unittest.skipUnless(shutil.which('chktex'), 'ChkTeX unavailable')
    def test_lint_relative(self):
        x = self.run_tool('lint.sh', 'main.tex')
        self.assertEqual(x.returncode, 0, x.stderr)
        self.assertTrue((self.p/'reports/chktex.txt').is_file())

    @unittest.skipUnless(shutil.which('chktex'), 'ChkTeX unavailable')
    def test_lint_protect_source(self):
        before = self.main.read_bytes()
        x = self.run_tool('lint.sh', self.main, self.main)
        self.assertNotEqual(x.returncode, 0)
        self.assertEqual(self.main.read_bytes(), before)

    @unittest.skipUnless(shutil.which('chktex'), 'ChkTeX unavailable')
    def test_lint_protect_other_existing_file(self):
        dependency=self.p/'chapter.tex';dependency.write_text('preserve me')
        x=self.run_tool('lint.sh',self.main,dependency)
        self.assertNotEqual(x.returncode,0)
        self.assertEqual(dependency.read_text(),'preserve me')

    def test_commented_literal_delimiter(self):
        self.main.write_text('% \\begin{verbatim}\n\\ref{missing}\n% \\end{verbatim}\n')
        x = self.run_tool('source_integrity.py', self.main)
        self.assertEqual(x.returncode, 1, x.stderr)
        self.assertEqual(json.loads(x.stdout)['missing_references'], ['missing'])

    def test_real_literal_and_escaped_percent(self):
        self.main.write_text('\\begin{verbatim}\n% \\ref{fake}\n\\end{verbatim}\n\\verb|\\ref{fake2}|\n\\% \\label{real}\n\\ref{real}\n')
        x = self.run_tool('source_integrity.py', self.main)
        self.assertEqual(x.returncode, 0, x.stdout+x.stderr)

    def test_recursive_diagnostic_location(self):
        self.main.write_text('\\input{child}\n\\input{missing}\n')
        (self.p/'child.tex').write_text('Child.')
        x = self.run_tool('source_integrity.py', self.main)
        self.assertEqual(x.returncode, 1)
        self.assertEqual(json.loads(x.stdout)['missing_assets'][0]['source'], 'main.tex')

    def manifest(self, *args):
        return self.run_tool('build_manifest.py','--root',self.p,'--version-timeout','0.01',*args)

    def test_manifest_external_symlink(self):
        with tempfile.TemporaryDirectory() as external:
            target = Path(external)/'external.tex'; target.write_text('external')
            (self.p/'link.tex').symlink_to(target)
            x = self.manifest()
            self.assertEqual(x.returncode, 0, x.stderr)
            obj = json.loads((self.p/'build-manifest.json').read_text())
            self.assertEqual(obj['skipped_sources'][0]['path'], 'link.tex')

    def test_manifest_preserve_other_source(self):
        other = self.p/'other.tex'; other.write_text('protected')
        x = self.manifest('--output', other)
        self.assertNotEqual(x.returncode, 0)
        self.assertEqual(other.read_text(), 'protected')

    @unittest.skipUnless(shutil.which('fc-match'), 'fontconfig unavailable')
    def test_font_fallback_not_available(self):
        import runpy
        m = runpy.run_path(str(S / 'build_manifest.py'))
        result = m['font_match']('NoSuchFont987654321')
        self.assertFalse(result['available'])
        self.assertTrue(result['fallback'])

    def test_manifest_repeat(self):
        for _ in range(2):
            x = self.manifest(); self.assertEqual(x.returncode, 0, x.stderr)
        obj = json.loads((self.p/'build-manifest.json').read_text())
        self.assertNotIn('build-manifest.json', [i['path'] for i in obj['source_files']])

    def csv_fixture(self, short=False, malformed=False):
        headers = ['source_id','source_type','title','authors_or_editors','year','canonical_url_or_file_ref','discovery_platform','access_date','access_status','evidence_location_page_section','claim_supported','decision','optional']
        vals = ['S1','book','Title','Author','2026','file:a','local','2026-12-17','FULL_TEXT_REVIEWED','p.1','claim','INCLUDE','']
        f = self.p/'register.csv'
        with f.open('w',newline='') as h:
            w=csv.writer(h); w.writerow(headers)
            if malformed: h.write(','.join(vals[:-1])+',"unclosed\n')
            else: w.writerow(vals[:-1] if short else vals)
        return self.run_tool('validate_research_register.py', f)

    def test_csv_short_row(self):
        self.assertNotEqual(self.csv_fixture(short=True).returncode, 0)
    def test_csv_unclosed_quote(self):
        self.assertNotEqual(self.csv_fixture(malformed=True).returncode, 0)
    def test_csv_valid(self):
        self.assertEqual(self.csv_fixture().returncode, 0)

    def test_dpi_overflow(self):
        pdf = self.p/'dummy.pdf'; pdf.write_bytes(b'not a PDF')
        x = self.run_tool('pdf_qa.sh', pdf, env={**os.environ,'DPI':str(2**64+90)})
        self.assertEqual(x.returncode, 4, x.stderr)
        self.assertFalse(list(self.p.glob('*.qa.*')))

if __name__ == '__main__': unittest.main(verbosity=2)
