"""Exercise the actual reusable workflow's uploader without real credentials or an upload."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / '.github/workflows/firebase-app-distribution.yml'


class FirebaseDistributionTests(unittest.TestCase):
    def test_upload_uses_explicit_credentials_and_redacts_signed_urls_on_success_and_failure(self):
        doc = yaml.load(WORKFLOW.read_text(), Loader=yaml.BaseLoader)
        upload = doc['jobs']['distribute']['steps'][-1]['run']
        for status in (0, 17):
            with self.subTest(cli_exit=status), tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                cli = root / 'firebase'
                cli.write_text('''#!/usr/bin/env python3
import json, os, pathlib, stat, sys
key = pathlib.Path(os.environ['GOOGLE_APPLICATION_CREDENTIALS'])
assert stat.S_IMODE(key.stat().st_mode) == 0o600
assert json.loads(key.read_text()) == {'fixture': True}
assert 'FIREBASE_CREDENTIALS' not in os.environ and 'FIREBASE_TOKEN' not in os.environ
pathlib.Path(os.environ['RUNNER_TEMP'], 'args.json').write_text(json.dumps(sys.argv[1:]))
print('signed-download-url-fixture')
print('signed-download-url-fixture', file=sys.stderr)
sys.exit(int(os.environ['FIXTURE_STATUS']))
''')
                cli.chmod(0o755)
                result = subprocess.run(['bash', '-c', upload], capture_output=True, text=True, env={
                    **os.environ, 'RUNNER_TEMP': temporary, 'FIREBASE_CREDENTIALS': '{"fixture": true}',
                    'FIXTURE_STATUS': str(status), 'FIREBASE_TOKEN': 'unused-fixture', 'APP_ID': 'app-id',
                    'GROUPS_TO_NOTIFY': 'qa,release', 'APK_PATH': 'dir with spaces/game.apk',
                    'RELEASE_NOTES': 'release notes $() ;',
                })
                self.assertEqual(result.returncode, 1 if status else 0, result.stderr)
                self.assertNotIn('signed-download-url-fixture', result.stdout + result.stderr)
                self.assertEqual(json.loads((root / 'args.json').read_text()), [
                    '--non-interactive', '--json', 'appdistribution:distribute', 'dir with spaces/game.apk',
                    '--app', 'app-id', '--groups', 'qa,release', '--release-notes', 'release notes $() ;',
                ])
                self.assertEqual(list(root.glob('firebase-key.*')), [])
