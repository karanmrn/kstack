import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/skill-install-verification/verify.py'


class InstallVerificationTest(unittest.TestCase):
    def test_snapshot_and_check_detect_missing_companion_and_changed_custom_file(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / 'skills'
            (target / 'wrapper').mkdir(parents=True)
            custom = target / 'wrapper/SKILL.md'
            custom.write_text('custom')
            (target / 'sibling').mkdir()
            (target / 'sibling/SKILL.md').write_text('required')
            snapshot = root / 'snapshot.json'
            run = lambda *args: subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
            result = run('snapshot', target, snapshot, '--require', 'sibling')
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(snapshot.read_text())
            self.assertIn('sha256', data['files']['wrapper/SKILL.md'])
            self.assertIn('mode', data['files']['wrapper/SKILL.md'])
            self.assertEqual(run('check', target, snapshot).returncode, 0)
            custom.write_text('overwritten')
            self.assertNotEqual(run('check', target, snapshot).returncode, 0)
            custom.write_text('custom')
            (target / 'sibling/SKILL.md').unlink()
            result = run('check', target, snapshot)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('sibling', result.stdout + result.stderr)

    def test_mode_change_and_missing_required_skill_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'skills/demo').mkdir(parents=True)
            script = root / 'skills/demo/run'
            script.write_text('echo test')
            script.chmod(0o755)
            run = lambda *args: subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
            snap = root / 'snapshot.json'
            self.assertNotEqual(run('snapshot', root / 'skills', snap, '--require', 'missing').returncode, 0)
            self.assertEqual(run('snapshot', root / 'skills', snap).returncode, 0)
            script.chmod(0o644)
            self.assertNotEqual(run('check', root / 'skills', snap).returncode, 0)

    def test_linked_payload_changes_and_unreadable_links_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = root / 'skills'
            target.mkdir()
            payload = root / 'payload'
            payload.mkdir()
            custom = payload / 'SKILL.md'
            custom.write_text('custom')
            (target / 'wrapper').symlink_to(payload, target_is_directory=True)
            (target / 'linked-file').symlink_to(custom)
            snapshot = root / 'snapshot.json'
            run = lambda *args: subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)
            self.assertEqual(run('snapshot', target, snapshot, '--require', 'wrapper').returncode, 0)
            self.assertEqual(run('check', target, snapshot).returncode, 0)
            custom.write_text('overwritten')
            result = run('check', target, snapshot)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('wrapper/SKILL.md', result.stdout)
            self.assertIn('linked-file', result.stdout)
            custom.unlink()
            result = run('check', target, snapshot)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('Cannot verify', result.stdout)
            self.assertNotEqual(run('snapshot', target, snapshot).returncode, 0)
