"""Check sibling navigation in real, isolated skills CLI installations."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
CLI = [shutil.which('skills')] if shutil.which('skills') else None
SKIP_REASON = 'Neither skills nor npx is available on PATH'
if not CLI and shutil.which('npx'):
    candidate = [shutil.which('npx'), '--yes', 'skills']
    try:
        probe = subprocess.run(candidate + ['--version'], capture_output=True,
                               text=True, timeout=60)
        if probe.returncode == 0:
            CLI = candidate
        else:
            SKIP_REASON = 'skills is absent and npx skills failed: ' + probe.stderr.strip()
    except (OSError, subprocess.TimeoutExpired) as error:
        SKIP_REASON = f'skills is absent and npx skills could not run: {error}'
# The audit identified these skills as carrying sibling links or named wrappers.
AFFECTED = ('poteto-help', 'supervise-agent-fleet', 'create-formal-verification-skill',
            'delegate-to-model', 'full-stop', 'ketchup', 'ketchup-video',
            'mac-disk-cleanup', 'no-prose', 'principle-explain-the-number',
            'working-agreement', 'grill-me', 'grill-with-docs')


@unittest.skipUnless(CLI, SKIP_REASON)
class InstalledSiblingLinks(unittest.TestCase):
    def install(self, home, selected):
        env = {**os.environ, 'HOME': str(home), 'DISABLE_TELEMETRY': '1'}
        result = subprocess.run(
            CLI + ['add', str(ROOT), '--skill', selected, '--agent', 'codex',
             '--copy', '-y', '-g'], env=env, capture_output=True, text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return home / '.agents' / 'skills'

    def check_sibling_links(self, installed, name):
        skill = installed / name / 'SKILL.md'
        self.assertTrue(skill.is_file())
        for link in re.findall(r'\]\(([^ )]+)\)', skill.read_text()):
            if link.startswith('../'):
                self.assertTrue((skill.parent / link).is_file(), f'{name}: {link}')
            elif link.startswith('https://github.com/karanmrn/kstack/blob/master/skills/'):
                path = urlparse(link).path.split('/skills/', 1)[1]
                self.assertTrue((ROOT / 'skills' / path).is_file(), f'{name}: {link}')

    def test_full_pack_resolves_sibling_links_and_required_wrappers(self):
        with tempfile.TemporaryDirectory() as temp:
            installed = self.install(Path(temp), '*')
            for name in AFFECTED:
                with self.subTest(skill=name):
                    self.check_sibling_links(installed, name)
            for name in ('grilling', 'domain-modeling', 'full-send'):
                self.assertTrue((installed / name / 'SKILL.md').is_file())

    def test_each_affected_single_install_has_no_broken_sibling_links(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in AFFECTED:
                with self.subTest(skill=name):
                    home = Path(temp) / name
                    home.mkdir()
                    installed = self.install(home, name)
                    self.assertEqual([p.name for p in installed.iterdir()], [name])
                    self.check_sibling_links(installed, name)
