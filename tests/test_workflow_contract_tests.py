"""Exercise the receipt producer against isolated discovery roots."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/workflow_contract_tests.py"
SUITES = ("tests", ".github/actions/self-hosted-runners/test", ".github/actions/cubeage-sdk-pin/test")
CASE = "import unittest\nclass Case(unittest.TestCase):\n    def test_one(self): pass\n"


class ReceiptTest(unittest.TestCase):
    def run_fixture(self, directory, source, filename="test_case.py"):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp, "output")
            output.touch()
            for i, name in enumerate(SUITES):
                path = Path(tmp, name)
                if name == directory and source is None:
                    continue
                path.mkdir(parents=True)
                if name == directory:
                    if source:
                        (path / filename).write_text(source)
                else:
                    (path / f"test_{i}.py").write_text(CASE)
            proc = subprocess.run(
                [sys.executable, SCRIPT], cwd=tmp, capture_output=True, text=True,
                env=dict(os.environ, GITHUB_SHA="abc", GITHUB_OUTPUT=str(output)),
            )
            return proc, output.read_text()

    def test_counts_only_passes(self):
        mixed = CASE + "    def test_two(self): pass\n    def test_three(self): self.skipTest('skip')\n"
        proc, receipt = self.run_fixture(SUITES[1], mixed)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(receipt, "sha=abc\ncomplete=true\npassed=4\n")

    def test_no_receipt_for_invalid_suite(self):
        skipped = CASE.replace("pass", "self.skipTest('skip')")
        failed = CASE + "    def test_two(self): self.fail()\n"
        for directory in SUITES:
            for source, filename in ((None, ""), ("", ""), (CASE, "other.py"),
                                     (skipped, "test_skip.py"), (failed, "test_fail.py")):
                with self.subTest(directory=directory, source=source, filename=filename):
                    proc, receipt = self.run_fixture(directory, source, filename)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertEqual(receipt, "")
