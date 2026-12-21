"""Emit a workflow-lint receipt only after every required suite has passes."""
from concurrent.futures import ProcessPoolExecutor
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


def run_suite(directory):
    suite = unittest.TestLoader().discover(directory, pattern="test_*.py")
    result = unittest.TextTestRunner(resultclass=CountingResult).run(suite)
    if not result.wasSuccessful() or not result.passed:
        raise SystemExit(f"{directory}: suite failed or no tests passed")
    print(f"{directory}: {result.passed} passed")
    return result.passed


if __name__ == "__main__":
    total = 0
    for directory in SUITES:
        # A fresh process per root keeps same-named test modules independent.
        with ProcessPoolExecutor(max_workers=1) as worker:
            total += worker.submit(run_suite, directory).result()

    with open(os.environ["GITHUB_OUTPUT"], "a") as output:
        print(f"sha={os.environ['GITHUB_SHA']}", "complete=true", f"passed={total}", sep="\n", file=output)
