"""Regression checks for static audit findings and clean input."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'verify_bc.py'

class AuditTest(unittest.TestCase):
    def audit(self, contents, mode='core', suffix='.html'):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / ('fixture' + suffix)
            source.write_text(contents, encoding='utf-8')
            result = subprocess.run([sys.executable, str(SCRIPT), '--mode', mode, '--target', str(source), '--json'], capture_output=True, text=True)
            return result.returncode, json.loads(result.stdout)['issues']

    def test_literal_colors_and_variables(self):
        head = '<style>@font-face {font-family: BC Sans;} '
        for color in ('rgb(1,2,3)', 'hsl(1,2%,3%)', 'navy', '#123456'):
            code, _ = self.audit(head + 'p {color:' + color + '}</style>')
            self.assertEqual(code, 1, color)
        code, _ = self.audit(head + 'p {color:var(--color-text)}</style>')
        self.assertEqual(code, 0)

    def test_generator_shadow_and_image(self):
        code, issues = self.audit('const x={shadow: shared}; s.addImage({path: logo});', 'pptx', '.js')
        self.assertEqual(code, 1)
        self.assertTrue(any('shadow' in x['message'] for x in issues))
        self.assertTrue(any('altText' in x['message'] for x in issues))

    def test_relative_font_path(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'fonts').mkdir(); (root/'fonts'/'bc.woff2').write_bytes(b'font')
            (root/'font.css').write_text('@font-face {font-family: BC Sans;src:url(./fonts/bc.woff2)}')
            result = subprocess.run([sys.executable, str(SCRIPT), '--mode', 'core', '--target', str(root)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout)

if __name__ == '__main__': unittest.main()
