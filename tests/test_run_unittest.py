import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

RUNNER = Path(__file__).resolve().parents[1] / 'scripts/run_unittest.py'
PASS = '    def test_one(self): pass\n'
SKIP = '    @unittest.skip("fixture")\n    def test_skip(self): pass\n'


class RunnerTest(unittest.TestCase):
    def check_suite(self, methods, counts, success=False):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            if methods:
                (root / 'test_sample.py').write_text(
                    'import unittest\nclass Sample(unittest.TestCase):\n' + methods)
            output = root / 'receipt'
            output.touch()
            proc = subprocess.run(
                [sys.executable, RUNNER, root, '--github-output'],
                env=dict(os.environ, GITHUB_SHA='a' * 40, GITHUB_OUTPUT=str(output)),
                text=True, capture_output=True)
            self.assertEqual(proc.returncode == 0, success, proc.stderr)
            self.assertIn(counts, proc.stdout)
            self.assertEqual(output.read_text(),
                             'sha=' + 'a' * 40 + '\ncomplete=true\npassed=2\n' if success else '')

    def test_empty(self):
        self.check_suite('', 'ran=0 passed=0 skipped=0')

    def test_all_skipped(self):
        self.check_suite(SKIP, 'ran=1 passed=0 skipped=1')

    def test_partial_skip(self):
        self.check_suite(PASS + SKIP, 'ran=2 passed=1 skipped=1')

    def test_failure_and_error(self):
        self.check_suite(PASS + '    def test_fail(self): self.fail()\n'
                         '    def test_error(self): raise ValueError\n',
                         'ran=3 passed=1 skipped=0 failed=1 errors=1')

    def test_exact_count(self):
        self.check_suite(PASS + '    def test_two(self): pass\n',
                         'ran=2 passed=2 skipped=0', success=True)
