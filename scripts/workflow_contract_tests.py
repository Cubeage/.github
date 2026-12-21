"""Emit a workflow-lint receipt only after every required suite has passes."""
import os
import unittest

SUITES = (
    "tests",
    ".github/actions/self-hosted-runners/test",
    ".github/actions/cubeage-sdk-pin/test",
)


class CountingResult(unittest.TextTestResult):
    passed = 0

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed += 1


total = 0
for directory in SUITES:
    suite = unittest.TestLoader().discover(directory, pattern="test_*.py")
    result = unittest.TextTestRunner(resultclass=CountingResult).run(suite)
    if not result.wasSuccessful() or not result.passed:
        raise SystemExit(f"{directory}: suite failed or no tests passed")
    print(f"{directory}: {result.passed} passed")
    total += result.passed

with open(os.environ["GITHUB_OUTPUT"], "a") as output:
    print(f"sha={os.environ['GITHUB_SHA']}", "complete=true", f"passed={total}", sep="\n", file=output)
