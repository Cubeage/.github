"""Discover one suite and require every test to pass before issuing a receipt."""

import argparse
import os
import unittest


class Result(unittest.TextTestResult):
    passed = 0

    def addSuccess(self, test):
        super().addSuccess(test)
        self.passed += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory')
    parser.add_argument('--github-output', action='store_true')
    args = parser.parse_args()

    suite = unittest.TestLoader().discover(args.directory, pattern='test_*.py')
    result = unittest.TextTestRunner(resultclass=Result).run(suite)
    print(f'{args.directory}: ran={result.testsRun} passed={result.passed} '
          f'skipped={len(result.skipped)} failed={len(result.failures)} '
          f'errors={len(result.errors)} expected_failures={len(result.expectedFailures)} '
          f'unexpected_successes={len(result.unexpectedSuccesses)}')
    if (not result.wasSuccessful() or result.skipped or result.expectedFailures
            or not result.testsRun or result.passed != result.testsRun):
        raise SystemExit('Suite must be nonempty and every test must pass')

    if args.github_output:
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
            print('sha=' + os.environ['GITHUB_SHA'], file=output)
            print('complete=true', file=output)
            print(f'passed={result.passed}', file=output)


if __name__ == '__main__':
    main()
