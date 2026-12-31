"""Exercise the checkout installer in disposable homes."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/install.py'
MANIFEST = json.loads((ROOT / 'kstack.json').read_text())
CORE = {s['name'] for s in MANIFEST['skills'] if s.get('license') in {'MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause', 'ISC'}
        or s['source'] == MANIFEST['repository']}


def payload(folder):
    return {p.relative_to(folder): (p.read_bytes(), p.stat().st_mode & 0o111)
            for p in folder.rglob('*') if p.is_file() and '__pycache__' not in p.parts
            and p.name != '.DS_Store'}


class InstallTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.target = self.home / '.agents/skills'

    def run_cli(self, *args, success=True, home=None, script=SCRIPT, **env):
        result = subprocess.run(
            [sys.executable, str(script), *args], cwd=self.home,
            env=dict(os.environ, HOME=str(home or self.home), **env),
            capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(result.returncode == 0, success, result.stderr + result.stdout)
        return result.stdout + result.stderr

    def test_workflows(self):
        for name, companions in {
            'full-stop': {'babysit-pr'},
            'delivery-verification': {'working-agreement', 'pr-proof-images'},
            'grill-with-docs': {'grilling', 'domain-modeling'},
            'teach': {'how', 'why', 'unslop'},
            'ketchup-video': {'ketchup'},
            'no-prose': {'principle-encode-lessons-in-structure'},
            'delegate-to-model': set(),
        }.items():
            with self.subTest(name=name):
                home = self.home / name
                self.run_cli('--skill', name, home=home)
                self.assertEqual({p.name for p in (home / '.agents/skills').iterdir()},
                                 companions | {name})

    def test_every_single_core_install_has_exact_required_payloads(self):
        dependencies = MANIFEST['dependencies']
        for name in sorted(CORE):
            with self.subTest(name=name):
                home = self.home / name
                self.run_cli('--skill', name, home=home)
                target = home / '.agents/skills'
                expected = {name}
                pending = [name]
                while pending:
                    for sibling in dependencies.get(pending.pop(), {}).get('required', []):
                        if sibling not in expected:
                            expected.add(sibling)
                            pending.append(sibling)
                self.assertEqual({p.name for p in target.iterdir()}, expected)
                for installed in expected:
                    self.assertEqual(payload(target / installed), payload(ROOT / 'skills' / installed))

    def test_profiles_match_preview(self):
        self.assertEqual(set(MANIFEST['profiles']), {'debug', 'decide', 'review', 'delivery', 'factory'})
        for profile, roots in MANIFEST['profiles'].items():
            with self.subTest(profile=profile):
                home = self.home / profile
                args = ['--profile', profile]
                output = self.run_cli(*args, '--preview', home=home)
                self.assertFalse(home.exists())
                self.run_cli(*args, home=home)
                names = {p.name for p in (home / '.agents/skills').iterdir()}
                self.assertTrue(set(roots) <= names)
                self.assertEqual(names, {line.split()[1] for line in output.splitlines()
                                         if line.startswith('install ')})
                self.assertLess(len(names), 10)

    def test_factory_profile_installs_the_workflow_and_its_companions(self):
        names = {'software-factory', 'compare-builds', 'land-batch', 'skill-evaluation',
                 'design-principles', 'project-goals', 'empirical-research'}
        automatic = {'software-factory', 'compare-builds', 'land-batch'}
        preview = self.run_cli('--profile', 'factory', '--preview')
        lines = preview.splitlines()
        routed = {line.split()[1] for line, following in zip(lines, lines[1:])
                  if line.startswith('install ') and
                  following.strip() == 'Claude=auto, Codex=auto, Claude after sync=auto'}
        self.assertEqual(routed, automatic)
        self.run_cli('--profile', 'factory')
        self.assertEqual({path.name for path in self.target.iterdir()}, names)
        for name in names:
            self.assertEqual(payload(self.target / name), payload(ROOT / 'skills' / name))

    def test_decide_profile_only_installs_the_three_explicit_skills(self):
        expected = {'design-principles', 'project-goals', 'empirical-research'}
        preview = self.run_cli('--profile', 'decide', '--preview')
        self.assertEqual(preview.count('Claude=explicit-only, Codex=explicit-only,'), len(expected))
        self.run_cli('--profile', 'decide')
        self.assertEqual({path.name for path in self.target.iterdir()}, expected)

    def test_repeated_selection_and_cyclic_calls_install_once(self):
        fixture = self.home / 'repo'
        manifest = {'repository': 'local', 'skills': [], 'dependencies': {}}
        for name, other in [('first', 'second'), ('second', 'first')]:
            folder = fixture / 'skills' / name
            folder.mkdir(parents=True)
            (folder / 'SKILL.md').write_text(name)
            manifest['skills'].append({'name': name, 'source': 'local'})
            manifest['dependencies'][name] = {'required': [other]}
        path = fixture / 'kstack.json'
        path.write_text(json.dumps(manifest))
        args = ['--root', str(fixture), '--skill', 'first', '--skill', 'first']
        self.assertIn('Installed 2 skills', self.run_cli(*args))
        self.assertEqual({p.name for p in self.target.iterdir()}, {'first', 'second'})
        manifest['dependencies']['second']['required'].append('missing')
        path.write_text(json.dumps(manifest))
        home = self.home / 'fresh'
        self.assertIn('missing', self.run_cli(*args, home=home, success=False))
        self.assertFalse(home.exists())

    def test_manifest_links_have_one_kind_and_resolve_to_core_skills(self):
        for name, links in MANIFEST['dependencies'].items():
            with self.subTest(name=name):
                self.assertIn(name, CORE)
                self.assertFalse(set(links) - {'required', 'conditional', 'reference_only'})
                siblings = [sibling for group in links.values() for sibling in group]
                self.assertFalse(set(siblings) - CORE)
                self.assertEqual(len(siblings), len(set(siblings)))

    def test_optional_preview_needs_no_git_or_network(self):
        output = self.run_cli('--optional', 'design', '--preview', PATH='')
        expected = {s['name']: s['commit'] for s in MANIFEST['optional']
                    if 'design' in [s['family'], *s.get('additional_families', [])]
                    and s['license'] not in ('none', 'unknown')}
        self.assertTrue(expected)
        self.assertEqual({line.split()[1]: line.split('@')[-1] for line in output.splitlines()
                          if line.startswith('install ')}, expected)
        self.assertFalse(self.target.parent.exists())

    def test_preview_shows_background_and_explicit_host_policies(self):
        output = self.run_cli('--skill', 'gh-axi', '--skill', 'technical-writing', '--preview')
        self.assertIn('Claude=auto (background)', output)
        self.assertIn('Codex=explicit-only', output)
        self.assertFalse(self.target.parent.exists())

    def test_preview_is_read_only_even_in_a_fresh_export(self):
        export = self.home / 'export'
        shutil.copytree(ROOT / 'scripts', export / 'scripts',
                        ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy(ROOT / 'kstack.json', export)
        for name in ('ketchup-video', 'ketchup'):
            shutil.copytree(ROOT / 'skills' / name, export / 'skills' / name)
        before = list(export.rglob('*'))
        output = self.run_cli('--skill', 'ketchup-video', '--preview',
                              script=export / 'scripts/install.py')
        self.assertCountEqual(before, export.rglob('*'))
        self.assertFalse(self.target.parent.exists())
        pin = next(s['commit'] for s in MANIFEST['skills'] if s['name'] == 'ketchup')
        for text in (pin, 'required: ketchup', 'reference-only: bro', 'Claude=explicit-only',
                     'Codex=', 'Recovery'):
            self.assertIn(text, output)

    def test_upgrade_and_restore_custom_copy_through_linked_root(self):
        real = self.home / 'shared'
        custom = real / 'full-send'
        custom.mkdir(parents=True, mode=0o700)
        self.target.parent.mkdir()
        self.target.symlink_to(real)
        (custom / 'SKILL.md').write_bytes(b'custom\n')
        (custom / 'SKILL.md').chmod(0o640)
        (custom / 'notes').symlink_to('SKILL.md')
        (real / 'babysit-pr').symlink_to('missing')
        settings = self.home / '.claude/settings.json'
        settings.parent.mkdir()
        settings.write_bytes(b'{}\n')

        def snapshot():
            return (self.target.readlink(), real.stat().st_mode, custom.stat().st_mode,
                    (custom / 'SKILL.md').stat().st_mode, (custom / 'SKILL.md').read_bytes(),
                    (custom / 'notes').readlink(), settings.read_bytes())

        before = snapshot()
        args = ['--skill', 'full-send']
        preview = self.run_cli(*args, '--preview')
        for text in ('preserve full-send', 'preserve babysit-pr', str(real),
                     'conditional: leaving-pr-comments', 'Recovery'):
            self.assertIn(text, preview)
        self.assertEqual(set(real.iterdir()), {custom, real / 'babysit-pr'})
        self.assertEqual(snapshot(), before)
        self.run_cli(*args, success=False)
        self.assertEqual((real / 'babysit-pr').readlink(), Path('missing'))
        (real / 'babysit-pr').unlink()
        self.run_cli(*args)
        self.assertEqual(snapshot(), before)
        self.assertTrue((real / 'babysit-pr/SKILL.md').is_file())

        backup = self.home / 'saved'
        custom.rename(backup)
        self.run_cli(*args)
        self.assertEqual(payload(custom), payload(ROOT / 'skills/full-send'))
        custom.rename(self.home / 'replacement')
        backup.rename(custom)
        self.assertEqual(snapshot(), before)

    def test_invalid_selections_do_not_write(self):
        for args in [('--skill', 'kun'), ('--skill', '../outside'), ('--profile', 'missing'),
                     ('--profile', 'delivery', '--optional'), ('--skill', 'missing')]:
            with self.subTest(args=args):
                self.run_cli(*args, success=False)
                self.assertFalse(self.target.parent.exists())

    def test_broken_target_link_blocks_preview_and_install(self):
        self.target.parent.mkdir()
        self.target.symlink_to('unavailable')
        for flags in [('--preview',), ()]:
            result = self.run_cli('--skill', 'teach', *flags, success=False)
            self.assertIn(str(self.target), result)
            self.assertEqual(self.target.readlink(), Path('unavailable'))
            self.assertEqual(list(self.target.parent.iterdir()), [self.target])
