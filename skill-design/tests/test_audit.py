"""Verify audit summaries and exit codes without a browser or external dependencies."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[1]


class AuditTests(unittest.TestCase):
    def audit(self, axe=None, overflow=0):
        api = MagicMock()
        pw = api.sync_playwright.return_value.__enter__.return_value
        page = pw.chromium.launch.return_value.new_page.return_value
        page.goto.return_value.status = 200
        results = []
        for width in (320, 768):
            results.extend([None, {'content': width + overflow, 'viewport': width}])
            if axe is not None:
                results.append(axe)
        page.evaluate.side_effect = results
        main = runpy.run_path(str(ROOT / 'scripts/audit_ui.py'))['main']
        with tempfile.TemporaryDirectory() as temp:
            argv = ['audit_ui.py', '--url', 'https://example.test', '--output', temp,
                    '--widths', '320', '768', '--strict']
            if axe is not None:
                argv.extend(['--axe', __file__])
            output = StringIO()
            with patch.dict(sys.modules, {'playwright.sync_api': api}), \
                    patch.object(sys, 'argv', argv), redirect_stdout(output):
                status = main()
            report = json.loads((Path(temp) / 'report.json').read_text(encoding='utf-8'))
        summary = json.loads(output.getvalue())
        self.assertEqual(bool(summary['error']), status == 2)
        self.assertEqual(summary['completed'], len(report['checks']))
        for field in ('error', 'axe_incomplete_count', 'axe_violations_count'):
            self.assertEqual(summary[field], report[field])
        return status, summary['axe_incomplete_count'], summary['axe_violations_count']

    def test_no_axe_and_clean_axe_are_distinct(self):
        self.assertEqual(self.audit(), (0, None, None))
        self.assertEqual(self.audit(overflow=1), (1, None, None))
        self.assertEqual(self.audit({'incomplete': [], 'violations': []}), (0, 0, 0))

    def test_invalid_axe_result_is_an_analysis_error(self):
        self.assertEqual(self.audit({'violations': []}), (2, None, None))

    def test_strict_counts_incomplete_rules_separately_per_width(self):
        axe = {'incomplete': [{'id': 'color-contrast'}], 'violations': []}
        self.assertEqual(self.audit(axe), (0, 2, 0))
        axe['violations'] = [{'id': 'label'}, {'id': 'button-name'}]
        self.assertEqual(self.audit(axe), (1, 2, 4))


if __name__ == '__main__':
    unittest.main()
