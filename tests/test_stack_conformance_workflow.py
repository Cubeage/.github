"""Keep the shared stack checker on the required CI path and working tree."""

from pathlib import Path
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
BASE = "${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha || (github.event_name == 'push' && github.event.before) }}"


def load(name):
    return yaml.load((ROOT / '.github/workflows' / name).read_text(), Loader=yaml.BaseLoader)


class StackConformanceWorkflowTest(unittest.TestCase):
    def test_self_adoption_uses_required_verdict_for_all_events(self):
        ci = load('ci.yml')
        self.assertIn('pull_request', ci['on'])
        self.assertIn('merge_group', ci['on'])
        self.assertEqual(ci['on']['push'], {'branches': ['main']})
        jobs = ci['jobs']
        self.assertEqual(jobs['stack-conformance']['uses'], './.github/workflows/stack-conformance.yml')
        verdict = jobs['ci-ok']
        self.assertIn('stack-conformance', verdict['needs'])
        self.assertIn('stack-conformance', verdict['steps'][0]['with']['required'].strip().split(','))

    def test_reuses_upstream_checker_on_exact_base_and_full_worktree(self):
        shared = load('stack-conformance.yml')
        self.assertEqual(set(shared['on']), {'workflow_call'})
        self.assertEqual(shared['permissions'], {'contents': 'read'})
        guard, checkout, checker = shared['jobs']['stack-conformance']['steps']
        self.assertEqual(guard['env']['BASE'], BASE)
        self.assertNotIn('continue-on-error', guard)
        self.assertEqual(checkout['with']['persist-credentials'], 'false')
        self.assertNotIn('sparse-checkout', checkout['with'])
        self.assertEqual(checker['uses'], 'SylphxAI/.github/.github/actions/stack-conformance@main')
        self.assertEqual(checker['with']['base'], BASE)
        self.assertNotIn('continue-on-error', checker)
