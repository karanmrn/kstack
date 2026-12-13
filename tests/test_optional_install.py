import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'install.py'
sys.path.insert(0, str(SCRIPT.parent))

import install as optional_install
import kstack

MIT_TEXT = (SCRIPT.parent.parent / 'LICENSE').read_text().replace('Karan Manoharan', 'Example')
APACHE_TEXT = (SCRIPT.parent.parent / 'tests/fixtures/licenses/Apache-2.0.txt').read_text()


class OptionalInstallTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'repo'
        self.home = Path(self.temp.name) / 'home'
        self.upstream = Path(self.temp.name) / 'upstream'
        self.target = self.home / '.agents' / 'skills'
        core = self.root / 'skills' / 'core'
        core.mkdir(parents=True)
        (core / 'SKILL.md').write_text('core')
        self.skills = []
        for family, name, path in [
            ('design', 'animate', 'skills/animate'),
            ('research', 'last30days', 'skills/last30days'),
            ('workflows', 'rpi', 'plugins/rpi/skills/rpi'),
        ]:
            source = self.upstream / path
            source.mkdir(parents=True)
            (source / 'SKILL.md').write_text(name)
            self.skills.append({'name': name, 'family': family, 'source': str(self.upstream), 'path': path, 'license': 'MIT'})
        (self.upstream / 'LICENSE').write_text(MIT_TEXT)
        (self.upstream / 'skills/animate/LICENSE').write_text(MIT_TEXT)
        subprocess.run(['git', 'init', '-q', str(self.upstream)], check=True)
        self.commit()
        self.revision = subprocess.check_output(['git', '-C', str(self.upstream), 'rev-parse', 'HEAD'], text=True).strip()
        for skill in self.skills:
            skill['commit'] = self.revision
        self.write_manifest()
        (self.upstream / 'LICENSE').write_text('Later licence\n')
        (self.upstream / 'skills/animate/SKILL.md').write_text('later payload')
        self.commit()

    def commit(self):
        subprocess.run(['git', '-C', str(self.upstream), 'add', '.'], check=True)
        subprocess.run(['git', '-C', str(self.upstream), '-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'fixture'], check=True)

    def write_manifest(self):
        (self.root / 'kstack.json').write_text(json.dumps({'optional': self.skills}))

    def run_installer(self, *args, home=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), '--root', str(self.root), *args],
            env=dict(os.environ, HOME=str(home or self.home)), capture_output=True, text=True,
        )

    def test_requires_optional_selection_and_rejects_unknown_family(self):
        for args in [(), ('--optional', 'invalid')]:
            with self.subTest(args=args):
                result = self.run_installer(*args)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(self.target.exists())

    def test_selections_copy_only_requested_optional_skills_with_notices(self):
        for selection in ['design', 'research', 'workflows', 'all', None]:
            with self.subTest(selection=selection):
                home = self.home / str(selection)
                args = ['--optional'] + ([selection] if selection else [])
                result = self.run_installer(*args, home=home)
                self.assertEqual(result.returncode, 0, result.stderr)
                target = home / '.agents' / 'skills'
                expected = {'design': {'animate'}, 'research': {'last30days'}, 'workflows': {'rpi'}}
                names = expected.get(selection, {'animate', 'last30days', 'rpi'})
                self.assertEqual({p.name for p in target.iterdir()}, names)
                for name in names:
                    self.assertEqual((target / name / 'SKILL.md').read_text(), name)
                    note = (target / name / 'UPSTREAM.md').read_text()
                    self.assertIn(MIT_TEXT, note)
                    self.assertIn(self.revision, note)
                    self.assertIn(str(self.upstream), note)
                    skill = next(s for s in self.skills if s['name'] == name)
                    self.assertIn(skill['path'], note)
                if 'animate' in names:
                    self.assertEqual((target / 'animate/LICENSE').read_text(), MIT_TEXT)

    def test_shared_skill_installs_for_each_family_and_once_for_all(self):
        self.skills[0]['additional_families'] = ['workflows']
        self.write_manifest()
        for family, count in (('design', 1), ('workflows', 2), ('all', 3)):
            with self.subTest(family=family):
                home = self.home / family
                result = self.run_installer('--optional', family, home=home)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((home / '.agents/skills/animate/SKILL.md').read_text(), 'animate')
                self.assertIn(f'Installed {count} skills', result.stdout)
                self.assertIn('Preserved 0 existing folders.', result.stdout)

    def test_root_licence_and_provenance_survive_clone_cleanup(self):
        result = self.run_installer('--optional', 'all')
        self.assertEqual(result.returncode, 0, result.stderr)
        for skill in self.skills:
            with self.subTest(name=skill['name']):
                note = (self.target / skill['name'] / 'UPSTREAM.md').read_text()
                self.assertIn(MIT_TEXT, note)
                self.assertIn(self.revision, note)
                self.assertIn(skill['path'], note)
                self.assertIn(skill['source'], note)

    def test_unlicensed_upstream_is_not_copied(self):
        (self.upstream / 'LICENSE').unlink()
        (self.upstream / 'skills/animate/LICENSE').unlink()
        self.commit()
        revision = subprocess.check_output(['git', '-C', str(self.upstream), 'rev-parse', 'HEAD'], text=True).strip()
        for skill in self.skills:
            skill['commit'] = revision
        self.write_manifest()
        result = self.run_installer('--optional', 'all')
        self.assertNotEqual(result.returncode, 0)
        for skill in self.skills:
            self.assertFalse((self.target / skill['name']).exists())

    def test_link_only_skills_are_skipped_for_family_and_all(self):
        for license_id in ('none', 'unknown'):
            self.skills.append({'name': 'link-' + license_id, 'family': 'design', 'source': '/missing',
                                'path': 'skills/link-only', 'commit': self.revision, 'license': license_id})
        self.write_manifest()
        for selection in ('design', 'all'):
            with self.subTest(selection=selection):
                home = self.home / selection
                result = self.run_installer('--optional', selection, home=home)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((home / '.agents/skills/animate/SKILL.md').is_file())
                for license_id in ('none', 'unknown'):
                    self.assertFalse((home / '.agents/skills' / ('link-' + license_id)).exists())

    def test_catalog_marks_unrecognised_licences_link_only(self):
        optional = [dict(self.skills[0], name=name, license=license_id) for name, license_id in
                    [('unlicensed', 'none'), ('restricted', 'unknown'), ('permitted', 'MIT')]]
        manifest = {'skills': [], 'families': [], 'repository': 'example/repo', 'optional': optional}
        catalog = kstack.render_catalog(self.root, manifest)
        self.assertIn('| `unlicensed` (link-only) | design |', catalog)
        self.assertIn('| `restricted` (link-only) | design |', catalog)
        self.assertIn('| `permitted` | design |', catalog)

    def test_skill_level_apache_licence_and_references_are_installed(self):
        skill = self.skills[0]
        source = self.upstream / skill['path']
        (self.upstream / 'LICENSE').unlink()
        (source / 'LICENSE').unlink()
        (source / 'LICENSE.txt').write_text(APACHE_TEXT)
        (source / 'references').mkdir()
        (source / 'references/prompt-template.md').write_text('Threat model template')
        self.commit()
        skill['commit'] = subprocess.check_output(
            ['git', '-C', str(self.upstream), 'rev-parse', 'HEAD'], text=True
        ).strip()
        self.write_manifest()

        result = self.run_installer('--optional', 'design')

        self.assertEqual(result.returncode, 0, result.stderr)
        installed = self.target / skill['name']
        self.assertEqual((installed / 'references/prompt-template.md').read_text(), 'Threat model template')
        note = (installed / 'UPSTREAM.md').read_text()
        self.assertIn('Apache-2.0', note)
        self.assertIn(APACHE_TEXT.rstrip(), note)
        self.assertIn(skill['commit'], note)

    def test_restrictive_skill_licence_overrides_mit_root(self):
        (self.upstream / 'LICENSE').write_text(MIT_TEXT)
        (self.upstream / 'skills/animate/LICENSE').write_text(
            'PolyForm Shield License 1.0.0\nPermission is hereby granted, free of charge.\n'
        )
        self.commit()
        self.skills[0]['commit'] = subprocess.check_output(
            ['git', '-C', str(self.upstream), 'rev-parse', 'HEAD'], text=True
        ).strip()
        self.write_manifest()
        result = self.run_installer('--optional', 'design')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.target / 'animate').exists())

    def test_restrictive_descendant_is_not_installed(self):
        nested = self.upstream / 'skills/animate/references/LICENSE'
        nested.parent.mkdir()
        nested.write_text('Restricted licence')
        self.commit()
        self.skills[0]['commit'] = subprocess.check_output(
            ['git', '-C', str(self.upstream), 'rev-parse', 'HEAD'], text=True
        ).strip()
        self.write_manifest()
        result = self.run_installer('--optional', 'design')
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.target / 'animate').exists())

    def test_existing_destinations_need_no_upstream(self):
        self.target.mkdir(parents=True)
        (self.target / 'animate').mkdir()
        (self.target / 'animate/SKILL.md').write_text('custom')
        (self.target / 'last30days').write_text('existing file')
        (self.target / 'rpi').symlink_to(self.target / 'missing')
        (self.target / 'core').mkdir()
        (self.target / 'core/SKILL.md').write_text('custom core')
        shutil.rmtree(self.upstream)
        for selection in ['design', 'research', 'workflows', 'all', None]:
            with self.subTest(selection=selection):
                args = ['--optional'] + ([selection] if selection else [])
                result = self.run_installer(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((self.target / 'animate/SKILL.md').read_text(), 'custom')
                self.assertEqual((self.target / 'last30days').read_text(), 'existing file')
                self.assertTrue((self.target / 'rpi').is_symlink())
                self.assertEqual((self.target / 'core/SKILL.md').read_text(), 'custom core')

    def test_mixed_existing_and_new_destinations(self):
        self.target.mkdir(parents=True)
        (self.target / 'animate').mkdir()
        (self.target / 'animate/SKILL.md').write_text('custom')
        self.skills[0]['source'] = str(self.upstream / 'unavailable')
        self.write_manifest()
        result = self.run_installer('--optional', 'all')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.target / 'animate/SKILL.md').read_text(), 'custom')
        self.assertTrue((self.target / 'last30days/UPSTREAM.md').is_file())
        self.assertTrue((self.target / 'rpi/UPSTREAM.md').is_file())

    def test_interrupted_install_leaves_no_destination_and_can_retry(self):
        copyfile = shutil.copyfile
        write_text = Path.write_text
        for failure in ['payload', 'provenance']:
            with self.subTest(failure=failure):
                home = self.home / failure
                target = home / '.agents' / 'skills'
                destination = target / 'animate'

                def copy_payload(source, path, **kwargs):
                    result = copyfile(source, path, **kwargs)
                    if failure == 'payload':
                        raise OSError('Interrupted payload copy')
                    return result

                def write_note(path, text, **kwargs):
                    result = write_text(path, text, **kwargs)
                    if path.name == 'UPSTREAM.md':
                        raise OSError('Interrupted provenance write')
                    return result

                argv = ['install.py', '--root', str(self.root), '--optional', 'all']
                with patch.dict(os.environ, HOME=str(home)), patch.object(sys, 'argv', argv):
                    with patch.object(shutil, 'copyfile', copy_payload), patch.object(Path, 'write_text', write_note):
                        with self.assertRaises((OSError, shutil.Error)):
                            optional_install.main()
                self.assertFalse(destination.exists())
                self.assertEqual(list(target.iterdir()), [])

                result = self.run_installer('--optional', 'all', home=home)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn('Installed 3 skills', result.stdout)
                for name in ['animate', 'last30days', 'rpi']:
                    self.assertEqual((target / name / 'SKILL.md').read_text(), name)
                    self.assertIn(MIT_TEXT, (target / name / 'UPSTREAM.md').read_text())

    def test_destination_created_during_staging_is_preserved(self):
        write_text = Path.write_text
        destination = self.target / 'animate'

        def write_note(path, text, **kwargs):
            if path.name == 'UPSTREAM.md':
                self.assertFalse(destination.exists())
                destination.mkdir()
                write_text(destination / 'SKILL.md', 'custom')
            return write_text(path, text, **kwargs)

        argv = ['install.py', '--root', str(self.root), '--optional', 'design']
        with patch.dict(os.environ, HOME=str(self.home)), patch.object(sys, 'argv', argv):
            with patch.object(Path, 'write_text', write_note):
                optional_install.main()
        self.assertEqual((destination / 'SKILL.md').read_text(), 'custom')
        self.assertFalse((destination / 'UPSTREAM.md').exists())
        self.assertEqual(list(self.target.iterdir()), [destination])


if __name__ == '__main__':
    unittest.main()
