"""Verify standalone example generation without Node or a network connection."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class NextExampleTests(unittest.TestCase):
    def test_copies_templates_and_preserves_existing_work(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'next example'
            cmd = [sys.executable, str(ROOT / 'scripts/create_next_example.py'), str(target)]
            subprocess.run(cmd, check=True, cwd=temp, capture_output=True)
            for name in ('layout.tsx', 'page.tsx', 'globals.css'):
                self.assertEqual((target / 'app' / name).read_bytes(),
                                 (ROOT / 'assets/next-example' / name).read_bytes())
            for name in ('tokens.css', 'appearance-presets.css'):
                self.assertEqual((target / 'public' / name).read_bytes(),
                                 (ROOT / 'assets' / name).read_bytes())
            package = json.loads((target / 'package.json').read_text(encoding='utf-8'))
            self.assertTrue(package['private'])
            self.assertEqual(set(package['dependencies']), {'next', 'react', 'react-dom'})
            self.assertFalse((target / 'node_modules').exists())

            page = target / 'app/page.tsx'
            page.write_bytes(b'local edits')
            self.assertEqual(subprocess.run(cmd, cwd=temp, capture_output=True).returncode, 2)
            self.assertEqual(page.read_bytes(), b'local edits')


if __name__ == '__main__':
    unittest.main()
