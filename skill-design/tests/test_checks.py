"""Regression tests for contrast, font coverage and packaged reference links."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]


class ContrastTests(unittest.TestCase):
    def check(self, fg, bg, required=None):
        command = [sys.executable, str(ROOT / 'scripts/check_design.py'), 'contrast',
                   '--foreground', fg, '--background', bg]
        if required:
            command += ['--require', required]
        return subprocess.run(command, capture_output=True, text=True)

    def test_information_mode_stays_compatible(self):
        r = self.check('#ffffff', '#ffffff')
        self.assertEqual(r.returncode, 0)
        self.assertEqual(json.loads(r.stdout)['ratio'], 1)

    def test_strict_fail_and_pass(self):
        for role in ['normal-text', 'large-text', 'non-text']:
            with self.subTest(role=role):
                self.assertEqual(self.check('#ffffff', '#ffffff', role).returncode, 1)
                self.assertEqual(self.check('#000000', '#ffffff', role).returncode, 0)

    def test_unrounded_threshold(self):
        self.assertEqual(self.check('#777777', '#ffffff', 'normal-text').returncode, 1)
        self.assertEqual(self.check('#767676', '#ffffff', 'normal-text').returncode, 0)
        self.assertEqual(self.check('#777777', '#ffffff', 'large-text').returncode, 0)

    def test_invalid_color(self):
        self.assertEqual(self.check('#fff', '#ffffff', 'normal-text').returncode, 2)


class FontTests(unittest.TestCase):
    def check(self, *args, missing=''):
        # A simulated font supports both alphabets and the ruble sign, but no digits.
        cmap = set(range(65, 123)) | set(range(0x0400, 0x0500)) | {ord('₽')}
        library = MagicMock()
        font = library.TTFont.return_value.__enter__.return_value
        font.getBestCmap.return_value = cmap.difference(map(ord, missing))
        font['name'].getDebugName.return_value = 'Fixture'
        main = runpy.run_path(str(ROOT / 'scripts/check_design.py'))['main']
        output = StringIO()
        with patch.dict(sys.modules, {'fontTools.ttLib': library}), redirect_stdout(output), \
                patch.object(sys, 'argv', ['check_design.py', 'font', 'fixture.ttf', *args]):
            status = main()
        return status, json.loads(output.getvalue())['groups']

    def test_symbols_are_optional_unless_required(self):
        status, groups = self.check()
        self.assertEqual(status, 0)
        self.assertNotIn('required', groups)
        self.assertIn('0', groups['symbols']['missing'])
        self.assertEqual(self.check('--require-chars', '₽')[0], 0)
        status, groups = self.check('--require-chars', '₽00№')
        self.assertEqual(status, 1)
        self.assertEqual(groups['required'], {'supported': 1, 'total': 3, 'missing': ['0', '№']})

    def test_extra_chars_do_not_replace_alphabets(self):
        for char in ('Ё', 'A'):
            with self.subTest(char=char):
                self.assertEqual(self.check('--require-chars', '₽', missing=char)[0], 1)


class PackageTests(unittest.TestCase):
    def test_markdown_file_links_exist(self):
        for file in ROOT.rglob('*.md'):
            for target in re.findall(r'\]\(([^)]+)\)', file.read_text(encoding='utf-8')):
                if '://' in target or target.startswith('#'):
                    continue
                with self.subTest(file=str(file), target=target):
                    self.assertTrue((file.parent / target.split('#')[0]).exists())


if __name__ == '__main__':
    unittest.main()
