"""Exercise the receipt producer against isolated discovery roots."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/workflow_contract_tests.py"
SUITES = runpy.run_path(str(SCRIPT))["SUITES"]
CASE = "import unittest\nclass Case(unittest.TestCase):\n    def test_one(self): pass\n"


class ReceiptTest(unittest.TestCase):
    def run_fixture(self, directory, source, filename="test_same.py"):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp, "output")
            output.touch()
            for name in SUITES:
                code, file = (source, filename) if name == directory else (CASE, "test_same.py")
                if code is not None:
                    path = Path(tmp, name)
                    path.mkdir(parents=True)
                    if code:
                        (path / file).write_text(code)
            proc = subprocess.run(
                [sys.executable, SCRIPT], cwd=tmp, capture_output=True, text=True,
                env=dict(os.environ, GITHUB_SHA="abc", GITHUB_OUTPUT=str(output)),
            )
            return proc, output.read_text()

    def test_counts_only_passes(self):
        self.assertEqual(len(set(SUITES)), 3)
        mixed = CASE + "    def test_two(self): pass\n    def test_three(self): self.skipTest('skip')\n"
        for directory in SUITES:
            for source, count in ((CASE, 3), (mixed, 4)):
                with self.subTest(directory=directory, count=count):
                    proc, receipt = self.run_fixture(directory, source)
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    self.assertEqual(receipt, f"sha=abc\ncomplete=true\npassed={count}\n")

    def test_no_receipt_for_invalid_suite(self):
        skipped = CASE.replace("pass", "self.skipTest('skip')")
        failed = CASE + "    def test_two(self): self.fail()\n"
        for directory in SUITES:
            for source, filename in ((None, ""), ("", ""), (CASE, "other.py"),
                                     (skipped, "test_same.py"), (failed, "test_same.py")):
                with self.subTest(directory=directory, source=source, filename=filename):
                    proc, receipt = self.run_fixture(directory, source, filename)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertEqual(receipt, "")
