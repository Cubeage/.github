"""Run the reusable workflow's actual Python step, not a second validator."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github/workflows/proof.yml"
SCRIPT = yaml.safe_load(WORKFLOW.read_text())["jobs"]["verify"]["steps"][0]["run"]
SHA = "a" * 40
OUTPUTS = dict(sha=SHA, complete="true", passed="12")
GOOD = dict(result="success", outputs=OUTPUTS)


class ProofTest(unittest.TestCase):
    def test_receipts(self):
        def run(reason=None, **changes):
            env = dict(REQUIRED='["a","b"]', RESULTS=json.dumps(dict(a=GOOD, b=GOOD)), GITHUB_SHA=SHA)
            env.update(changes)
            with self.subTest(changes=changes):
                proc = subprocess.run([sys.executable, "-c", SCRIPT], env=env, capture_output=True, text=True)
                self.assertEqual(proc.returncode, 1 if reason else 0, proc.stderr)
                if reason:
                    self.assertIn(reason, proc.stderr)
                else:
                    for key in "ab":
                        self.assertIn(f"PASS '{key}' sha={SHA} complete=true passed=12", proc.stdout)

        run()
        for manifest in ('[]', '{}', '[1]', '[""]', '["a","a"]', '{'):
            run("FAIL:", REQUIRED=manifest)
        for results in ('{', '[]', 'null'):
            run("FAIL:", RESULTS=results)
        for sha in ("", "a" * 39, "g" * 40):
            run("invalid GITHUB_SHA", GITHUB_SHA=sha)
        run("missing job", RESULTS=json.dumps(dict(a=GOOD)))
        run("invalid job", RESULTS=json.dumps(dict(a=GOOD, b=None)))

        def reject(reason, **job):
            run(reason, RESULTS=json.dumps(dict(a=GOOD, b={**GOOD, **job})))

        for result in ("skipped", "failure", "cancelled", None, "403"):
            reject("expected success", result=result)
        reject("invalid outputs", outputs=None)
        reject("mismatched sha", outputs=dict(OUTPUTS, sha="b" * 40))
        for complete in ("false", True, None):
            reject("incomplete", outputs=dict(OUTPUTS, complete=complete))
        for passed in ("0", "00", "", "-1", "1.0", "１", "1 ", True, 1, None):
            reject("positive ASCII", outputs=dict(OUTPUTS, passed=passed))
