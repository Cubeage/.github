"""Keep mutable refs inside the enterprise's shared workflow repositories."""
import pathlib
import re
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENTERPRISE = {'sylphxai/.github', 'cubeage/.github', 'epiowai/.github', 'ozyrixltd/.github'}
COMMIT = re.compile(r'[0-9a-fA-F]{40}')


def steps_refs(steps):
    for step in steps:
        if 'uses' in step:
            yield step['uses']


def refs(doc):
    for job in doc.get('jobs', {}).values():
        if 'uses' in job:
            yield job['uses']
        yield from steps_refs(job.get('steps', []))
    yield from steps_refs(doc.get('runs', {}).get('steps', []))


def trusted_ref(value):
    if value.startswith(('./', '$/')):
        return True  # Local to the caller checkout or reusable workflow source.
    if value.startswith('docker://'):
        return re.search(r'@sha256:[0-9a-fA-F]{64}$', value) is not None
    target, _, ref = value.partition('@')
    repo = '/'.join(target.lower().split('/')[:2])
    return COMMIT.fullmatch(ref) is not None or (repo in ENTERPRISE and ref == 'main')


class WorkflowActionRefsTests(unittest.TestCase):
    def test_live_workflows_templates_and_composites_use_trusted_refs(self):
        for pattern in ('.github/workflows/*', 'workflow-templates/*', '.github/actions/**/action.*'):
            for path in sorted(ROOT.glob(pattern)):
                if path.suffix not in ('.yml', '.yaml'):
                    continue
                for ref in refs(yaml.load(path.read_text(), Loader=yaml.BaseLoader)):
                    with self.subTest(path=path.relative_to(ROOT), ref=ref):
                        self.assertTrue(trusted_ref(ref), 'Use a full commit SHA outside enterprise .github sources')

    def test_only_enterprise_shared_workflow_sources_can_use_main(self):
        for target in ('Cubeage/.github/.github/workflows/build.yml',
                       'SylphxAI/.github/.github/actions/needs-pass'):
            self.assertTrue(trusted_ref(target + '@main'))
            self.assertFalse(trusted_ref(target + '@feature'))
        for target in ('Cubeage/game/.github/workflows/build.yml', 'actions/checkout',
                       'SylphxAI/.github-lookalike/.github/actions/needs-pass'):
            self.assertFalse(trusted_ref(target + '@main'))
            self.assertFalse(trusted_ref(target + '@' + 'a' * 39))
            self.assertTrue(trusted_ref(target + '@' + 'a' * 40))
