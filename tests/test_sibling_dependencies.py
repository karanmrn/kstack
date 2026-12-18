"""Check full and single-skill installations through the skills CLI."""
import os
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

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
class InstalledSkills(unittest.TestCase):
    def install(self, home, selected):
        env = {**os.environ, 'HOME': str(home), 'DISABLE_TELEMETRY': '1'}
        result = subprocess.run(
            CLI + ['add', str(ROOT), '--skill', selected, '--agent', 'codex',
             '--copy', '-y', '-g'], env=env, capture_output=True, text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return home / '.agents' / 'skills'

    def test_clean_install_preserves_host_policy_files(self):
        with tempfile.TemporaryDirectory() as temp:
            installed = self.install(Path(temp), '*')
            policies = {
                'gh-axi': ('SKILL.md',),
                'benchmark-checklist': ('SKILL.md', 'agents/openai.yaml'),
                'technical-writing': ('SKILL.md', 'agents/openai.yaml'),
            }
            for name, paths in policies.items():
                with self.subTest(skill=name):
                    for relative in paths:
                        source = ROOT / 'skills' / name / relative
                        target = installed / name / relative
                        self.assertTrue(target.is_file(), str(target))
                        self.assertEqual(target.read_bytes(), source.read_bytes())

    def test_full_pack_installs_declared_core_skills(self):
        with tempfile.TemporaryDirectory() as temp:
            installed = self.install(Path(temp), '*')
            manifest = json.loads((ROOT / 'kstack.json').read_text())
            for name in (skill['name'] for skill in manifest['skills']
                         if skill.get('license') in {'MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'ISC'}
                         or skill['source'] == manifest['repository']):
                with self.subTest(skill=name):
                    self.assertTrue((installed / name / 'SKILL.md').is_file())

    def test_each_affected_single_install_installs_only_selected_skill(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in AFFECTED:
                with self.subTest(skill=name):
                    home = Path(temp) / name
                    home.mkdir()
                    installed = self.install(home, name)
                    self.assertEqual([p.name for p in installed.iterdir()], [name])
                    self.assertTrue((installed / name / 'SKILL.md').is_file())
