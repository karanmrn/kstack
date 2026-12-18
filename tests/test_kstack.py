import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import kstack  # noqa: E402

MIT_TEXT = (REPO_ROOT / "LICENSE").read_text().replace("Karan Manoharan", "Example")
FAMILIES = [
    {"name": "Upstream", "sources": ["example/skills", "other/*"]},
    {"name": "kstack", "sources": ["me/kstack"]},
]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_repo(path: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        write(path / name, text)
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    subprocess.run(["git", "-C", str(path), "add", "-A"], check=True)
    subprocess.run(
        ["git", "-C", str(path), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init"],
        check=True,
    )


class KstackTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "repo"
        self.upstream = Path(self.temp.name) / "upstream"
        write(
            self.root / "kstack.json",
            json.dumps(
                {
                    "repository": "me/kstack",
                    "families": FAMILIES,
                    "skills": [{"name": "own", "source": "me/kstack", "path": "skills/own"}],
                }
            ),
        )
        write(self.root / "skills" / "own" / "SKILL.md", "---\nname: own\ndescription: Own skill.\n---\n")
        write(self.root / "README.md", "# kstack\n\n<!-- kstack:skills:start -->\nold\n<!-- kstack:skills:end -->\n")

    def tearDown(self):
        self.temp.cleanup()

    def manifest(self) -> dict:
        return json.loads((self.root / "kstack.json").read_text(encoding="utf-8"))

    def test_catalog_publishes_host_invocation_modes(self):
        write(self.root / "skills/own/SKILL.md", "---\nname: own\ndescription: Own skill.\ndisable-model-invocation: true\n---\n")
        write(self.root / "skills/own/agents/openai.yaml", "policy:\n  allow_implicit_invocation: false\n")
        catalog = kstack.render_catalog(self.root, self.manifest())
        self.assertIn("| Claude (clean) | Codex (clean) | Claude (after sync) |", catalog)
        self.assertIn("| explicit-only | explicit-only | explicit-only |", catalog)

    def test_catalog_counts_included_and_link_only_skills_separately(self):
        manifest = self.manifest()
        manifest["skills"].append({"name": "linked", "source": "example/skills", "path": "skills/linked", "license": "none"})
        catalog = kstack.render_catalog(self.root, manifest)
        self.assertIn("1 included skill and 1 link-only skill", catalog)

    def test_render_rejects_duplicate_optional_destinations(self):
        manifest = self.manifest()
        manifest["optional"] = [
            {"name": "same", "family": family, "source": "example/skills", "path": "skills/same", "license": "MIT"}
            for family in ("design", "workflows")
        ]
        write(self.root / "kstack.json", json.dumps(manifest))
        with self.assertRaisesRegex(SystemExit, "duplicate optional destination.*same"):
            kstack.render(self.root)

    def select_from(self, skills: dict) -> list[str]:
        lock = Path(self.temp.name) / "lock.json"
        lock.write_text(json.dumps({"skills": skills}), encoding="utf-8")
        return kstack.select(self.root, lock)

    def test_restrictive_licence_with_mit_opening_is_not_mit(self):
        shield = 'PolyForm Shield License 1.0.0\nPermission is hereby granted, free of charge, to any person.\nYou may not compete with the licensor.\n'
        self.assertEqual(kstack.detect_license(shield), 'unknown')
        self.assertEqual(kstack.detect_license(MIT_TEXT), 'MIT')
        self.assertEqual(kstack.detect_license(MIT_TEXT + '\nAdditional restriction: no commercial use.\n'), 'unknown')

    def test_mit_heading_must_be_complete(self):
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('MIT License', 'The MIT License (MIT)', 1)), 'MIT')
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('MIT License', 'MIT License - non-commercial use only', 1)), 'unknown')

    def test_mit_copyright_notice_rejects_restrictions(self):
        restricted = MIT_TEXT.replace('Example', 'Example - non-commercial use only')
        self.assertEqual(kstack.detect_license(restricted), 'unknown')
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('Example', 'Example no commercial distribution')), 'unknown')
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('2026 Example', '2020-2026 Example')), 'MIT')
        self.assertEqual(kstack.detect_license(MIT_TEXT), 'MIT')
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('Example', 'kunchenguid')), 'MIT')
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('Example', 'Example Software Ltd')), 'MIT')
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('Example', 'Example, Inc. 2026')), 'MIT')
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('Example', 'Example and Contributors')), 'MIT')
        self.assertEqual(kstack.detect_license(MIT_TEXT.replace('Example', 'Example No Commercial Distribution')), 'unknown')

    def test_complete_spdx_licences_and_restrictions(self):
        for license_id in ('Apache-2.0', 'ISC', 'BSD-2-Clause', 'BSD-3-Clause'):
            with self.subTest(license_id=license_id):
                text = (REPO_ROOT / 'tests/fixtures/licenses' / (license_id + '.txt')).read_text()
                if license_id != 'Apache-2.0':
                    text = text.replace('<year>', '2026').replace('<owner>', 'Example')
                self.assertEqual(kstack.detect_license(text), license_id)
                self.assertEqual(kstack.detect_license(text + '\nNo commercial distribution.\n'), 'unknown')

    def test_rejects_prohibited_redistribution_in_copyright(self):
        text = MIT_TEXT.replace('Example', 'Example - redistribution prohibited')
        self.assertEqual(kstack.detect_license(text), 'unknown')

    def test_copyright_restrictions_are_rejected_for_all_short_licences(self):
        texts = {'MIT': MIT_TEXT}
        for license_id in ('ISC', 'BSD-2-Clause', 'BSD-3-Clause'):
            texts[license_id] = (REPO_ROOT / 'tests/fixtures/licenses' / (license_id + '.txt')).read_text().replace('<year>', '2026').replace('<owner>', 'Example')
        for license_id, text in texts.items():
            with self.subTest(license_id=license_id):
                self.assertEqual(kstack.detect_license(text.replace('Example', 'Example - redistribution disallowed')), 'unknown')
                self.assertEqual(kstack.detect_license(text), license_id)

    def test_copyright_headers_accept_reservation_and_reject_bans(self):
        texts = {'MIT': MIT_TEXT}
        for license_id in ('ISC', 'BSD-2-Clause', 'BSD-3-Clause'):
            texts[license_id] = (REPO_ROOT / 'tests/fixtures/licenses' / (license_id + '.txt')).read_text().replace('<year>', '2026').replace('<owner>', 'Example')
        for license_id, text in texts.items():
            with self.subTest(license_id=license_id):
                self.assertEqual(kstack.detect_license(text.replace('Example', 'Example. All rights reserved.')), license_id)
                self.assertEqual(kstack.detect_license(text.replace('Example', 'Example - commercial use banned')), 'unknown')

    def test_apache_appendix_accepts_owner_but_rejects_restrictions(self):
        text = (REPO_ROOT / 'tests/fixtures/licenses/Apache-2.0.txt').read_text()
        text = text.replace('Copyright [yyyy] [name of copyright owner]', 'Copyright 2026 Example')
        self.assertEqual(kstack.detect_license(text), 'Apache-2.0')
        self.assertEqual(kstack.detect_license(text.replace('Example', 'Example - commercial use banned')), 'unknown')
        self.assertEqual(kstack.detect_license(text + '\nCommercial use banned.\n'), 'unknown')

    def test_copyright_header_grammar_across_licences(self):
        texts = {'MIT': MIT_TEXT}
        for license_id in ('ISC', 'BSD-2-Clause', 'BSD-3-Clause', 'Apache-2.0'):
            text = (REPO_ROOT / 'tests/fixtures/licenses' / (license_id + '.txt')).read_text()
            texts[license_id] = (text.replace('<year>', '2026').replace('<owner>', 'Example')
                                 .replace('Copyright [yyyy] [name of copyright owner]', 'Copyright 2026 Example'))
        for license_id, text in texts.items():
            with self.subTest(license_id=license_id):
                for holder in ('Example no copying', 'Example permission withheld',
                               'Example; no copying', 'A' * 121):
                    self.assertEqual(kstack.detect_license(text.replace('Example', holder, 1)), 'unknown')
                self.assertEqual(kstack.detect_license(text.replace('Example', 'Example, Inc. and Other Ltd.', 1)), license_id)
                if license_id != 'Apache-2.0':
                    self.assertEqual(kstack.detect_license(text.replace('Example', 'Example\nCopyright 2024 Other Person', 1)), license_id)

    def test_restrictions_in_copyright_and_wrapped_body_markers(self):
        texts = {'MIT': MIT_TEXT}
        for license_id in ('ISC', 'BSD-2-Clause', 'BSD-3-Clause', 'Apache-2.0'):
            text = (REPO_ROOT / 'tests/fixtures/licenses' / (license_id + '.txt')).read_text()
            texts[license_id] = (text.replace('<year>', '2026').replace('<owner>', 'Example')
                                 .replace('Copyright [yyyy] [name of copyright owner]', 'Copyright 2026 Example'))
        markers = {'MIT': 'Permission is hereby', 'ISC': 'Permission to use',
                   'BSD-2-Clause': 'Redistribution and use', 'BSD-3-Clause': 'Redistribution and use',
                   'Apache-2.0': 'Licensed under the Apache License'}
        for license_id, text in texts.items():
            with self.subTest(license_id=license_id):
                self.assertEqual(kstack.detect_license(text.replace('Example', 'Example. No resale allowed.', 1)), 'unknown')
                marker = markers[license_id]
                wrapped = marker.lower().replace(' ', '\n', 1)
                self.assertEqual(kstack.detect_license(text.replace(marker, wrapped, 1)), license_id)

    def test_bsd_three_clause_accepts_named_copyright_holder(self):
        text = (REPO_ROOT / 'tests/fixtures/licenses/BSD-3-Clause.txt').read_text().replace('<year>', '2026').replace('<owner>', 'Example organisation')
        named = text.replace('the copyright holder', 'Example organisation', 1)
        self.assertEqual(kstack.detect_license(named), 'BSD-3-Clause')
        self.assertEqual(kstack.detect_license(named + '\nRedistribution disallowed.\n'), 'unknown')

    def test_vendor_rejects_incomplete_permissive_licences(self):
        for marker in ('Permission to use, copy, modify, and/or distribute',
                       'Redistribution and use in source and binary forms',
                       'Apache License\nVersion 2.0'):
            for location in ('LICENSE', 'skills/alpha/references/LICENSE'):
                with self.subTest(marker=marker, location=location):
                    repo = self.upstream / str(hash((marker, location)))
                    files = {'LICENSE': MIT_TEXT, 'skills/alpha/SKILL.md': 'alpha'}
                    files[location] = marker + '\nNo commercial distribution\n'
                    make_repo(repo, files)
                    skill = {'name': 'alpha', 'source': 'example/skills', 'path': 'skills/alpha'}
                    self.assertFalse(kstack.vendor_skill(self.root / 'skills', skill, repo))

    def test_vendor_checks_suffixed_licences_at_all_levels(self):
        for location in ('skills/LICENSE-RESTRICTED', 'skills/alpha/LICENSE-RESTRICTED',
                         'skills/alpha/references/LICENSE-RESTRICTED'):
            with self.subTest(location=location):
                repo = self.upstream / location.replace('/', '_')
                make_repo(repo, {'LICENSE': MIT_TEXT, location: 'Restricted licence',
                                 'skills/alpha/SKILL.md': 'alpha'})
                skill = {'name': 'alpha', 'source': 'example/skills', 'path': 'skills/alpha'}
                self.assertFalse(kstack.vendor_skill(self.root / 'skills', skill, repo))

    def test_vendor_checks_all_nearest_ancestor_licences(self):
        for ancestor in ('', 'skills/group', 'skills/group/alpha'):
            with self.subTest(ancestor=ancestor):
                repo = self.upstream / ('example__' + (ancestor.replace('/', '_') or 'root'))
                prefix = ancestor + '/' if ancestor else ''
                make_repo(repo, {prefix + 'LICENSE': MIT_TEXT,
                                 prefix + 'LICENSE.txt': 'Restricted licence',
                                 'skills/group/alpha/SKILL.md': 'alpha'})
                skill = {'name': 'alpha', 'source': 'example/skills', 'path': 'skills/group/alpha'}
                self.assertFalse(kstack.vendor_skill(self.root / 'skills', skill, repo))
                self.assertEqual(skill['license'], 'unknown')

    def test_vendor_rejects_restricted_descendant(self):
        repo = self.upstream / 'example__skills'
        make_repo(repo, {'LICENSE': MIT_TEXT, 'skills/alpha/SKILL.md': 'alpha',
                         'skills/alpha/references/LICENSE': 'Restricted licence'})
        skill = {'name': 'alpha', 'source': 'example/skills', 'path': 'skills/alpha'}
        self.assertFalse(kstack.vendor_skill(self.root / 'skills', skill, repo))
        self.assertFalse((self.root / 'skills/alpha').exists())

    def test_vendor_prefers_intermediate_licence_to_root(self):
        repo = self.upstream / 'example__skills'
        make_repo(repo, {'LICENSE': MIT_TEXT, 'skills/group/LICENSE': 'Restricted licence', 'skills/group/alpha/SKILL.md': 'alpha'})
        skill = {'name': 'alpha', 'source': 'example/skills', 'path': 'skills/group/alpha'}
        self.assertFalse(kstack.vendor_skill(self.root / 'skills', skill, repo))
        self.assertEqual(skill['license'], 'unknown')
        self.assertFalse((self.root / 'skills/alpha').exists())

    def test_vendor_prefers_skill_licence_to_root(self):
        repo = self.upstream / 'example__skills'
        make_repo(repo, {'LICENSE': MIT_TEXT, 'skills/alpha/LICENSE': 'PolyForm Shield License 1.0.0\nPermission is hereby granted, free of charge.\n', 'skills/alpha/SKILL.md': 'alpha'})
        skill = {'name': 'alpha', 'source': 'example/skills', 'path': 'skills/alpha'}
        self.assertFalse(kstack.vendor_skill(self.root / 'skills', skill, repo))
        self.assertEqual(skill['license'], 'unknown')
        self.assertFalse((self.root / 'skills/alpha').exists())

    def test_vendor_finds_skill_licence_without_root_licence(self):
        repo = self.upstream / 'example__skills'
        make_repo(repo, {'skills/alpha/LICENSE': MIT_TEXT, 'skills/alpha/SKILL.md': 'alpha'})
        skill = {'name': 'alpha', 'source': 'example/skills', 'path': 'skills/alpha'}
        self.assertTrue(kstack.vendor_skill(self.root / 'skills', skill, repo))
        self.assertEqual(skill['license'], 'MIT')
        self.assertIn(MIT_TEXT, (self.root / 'skills/alpha/UPSTREAM.md').read_text())

    def test_select_keeps_only_family_skills_and_own_skills(self):
        names = self.select_from(
            {
                "Alpha": {"source": "example/skills", "skillPath": "skills/group/alpha/SKILL.md"},
                "beta": {"source": "other/tools", "skillPath": "skills/beta/SKILL.md"},
                "noise": {"source": "random/skills", "skillPath": "skills/noise/SKILL.md"},
            }
        )
        self.assertEqual(names, ["alpha", "beta", "own"])
        alpha = next(s for s in self.manifest()["skills"] if s["name"] == "alpha")
        self.assertEqual(alpha, {"name": "alpha", "source": "example/skills", "path": "skills/group/alpha"})

    def test_select_refuses_two_skills_with_one_folder_name(self):
        with self.assertRaises(SystemExit):
            self.select_from(
                {
                    "a": {"source": "example/skills", "skillPath": "x/dup/SKILL.md"},
                    "b": {"source": "other/tools", "skillPath": "y/dup/SKILL.md"},
                }
            )

    def test_select_does_not_restore_retired_skills(self):
        retired = (
            "cache-architecture", "compact-adviser", "provider-adapters",
            "provider-onboarding", "quota-interpretation", "release-ci",
        )
        lock = {
            name: {"source": "example/skills", "skillPath": f"skills/{name}/SKILL.md"}
            for name in retired
        }
        lock["quota-axi"] = {"source": "example/skills", "skillPath": "skills/quota-axi/SKILL.md"}

        self.assertEqual(self.select_from(lock), ["own", "quota-axi"])
        self.assertEqual({skill["name"] for skill in self.manifest()["skills"]}, {"own", "quota-axi"})

    def test_vendor_missing_payload_preserves_existing_skill_and_entry(self):
        repo = self.upstream / "example__skills"
        make_repo(repo, {"LICENSE": MIT_TEXT})
        target = self.root / "skills" / "alpha"
        write(target / "SKILL.md", "old skill\n")
        write(target / "UPSTREAM.md", "old notice\n")
        skill = {"name": "alpha", "source": "example/skills", "path": "skills/alpha",
                 "commit": "old commit", "license": "old licence"}
        before = skill.copy()

        with self.assertRaises(SystemExit):
            kstack.vendor_skill(self.root / "skills", skill, repo)

        self.assertEqual((target / "SKILL.md").read_text(), "old skill\n")
        self.assertEqual((target / "UPSTREAM.md").read_text(), "old notice\n")
        self.assertEqual(skill, before)

    def test_bulk_vendor_failure_preserves_all_skills_and_manifest(self):
        make_repo(self.upstream / "example__skills", {
            "LICENSE": MIT_TEXT, "skills/alpha/SKILL.md": "new alpha\n",
        })
        self.select_from({
            "alpha": {"source": "example/skills", "skillPath": "skills/alpha/SKILL.md"},
            "beta": {"source": "example/skills", "skillPath": "skills/beta/SKILL.md"},
        })
        for name in ("alpha", "beta"):
            write(self.root / "skills" / name / "SKILL.md", f"old {name}\n")
        before = (self.root / "kstack.json").read_bytes()

        with self.assertRaises(SystemExit):
            kstack.vendor(self.root, self.upstream)

        for name in ("alpha", "beta"):
            self.assertEqual((self.root / "skills" / name / "SKILL.md").read_text(), f"old {name}\n")
        self.assertEqual((self.root / "kstack.json").read_bytes(), before)

    def test_missing_payload_without_licence_preserves_existing_skill(self):
        repo = self.upstream / "example__skills"
        make_repo(repo, {"other/SKILL.md": "other\n"})
        target = self.root / "skills" / "alpha"
        write(target / "SKILL.md", "old skill\n")
        skill = {"name": "alpha", "source": "example/skills", "path": "skills/alpha"}
        before = skill.copy()

        with self.assertRaises(SystemExit):
            kstack.vendor_skill(self.root / "skills", skill, repo)

        self.assertEqual((target / "SKILL.md").read_text(), "old skill\n")
        self.assertEqual(skill, before)

    def test_failed_restore_keeps_backup(self):
        repo = self.upstream / "example__skills"
        make_repo(repo, {"LICENSE": MIT_TEXT, "skills/alpha/SKILL.md": "new\n"})
        target = self.root / "skills" / "alpha"
        write(target / "SKILL.md", "old\n")
        skill = {"name": "alpha", "source": "example/skills", "path": "skills/alpha"}
        rename = Path.rename

        def fail_install_and_restore(path, destination):
            if path.name in ("new", "old"):
                raise OSError("rename failed")
            return rename(path, destination)

        with patch.object(Path, "rename", fail_install_and_restore):
            with self.assertRaisesRegex(RuntimeError, "backup retained at") as caught:
                kstack.vendor_skill(self.root / "skills", skill, repo)

        backup = Path(str(caught.exception).split("backup retained at ", 1)[1])
        self.assertEqual((backup / "SKILL.md").read_text(), "old\n")

    def test_vendor_copy_failure_preserves_existing_skill_and_manifest(self):
        repo = self.upstream / "example__skills"
        make_repo(repo, {"LICENSE": MIT_TEXT, "skills/alpha/SKILL.md": "new skill\n"})
        self.select_from({"alpha": {"source": "example/skills", "skillPath": "skills/alpha/SKILL.md"}})
        target = self.root / "skills" / "alpha"
        write(target / "SKILL.md", "old skill\n")
        write(target / "UPSTREAM.md", "old notice\n")
        manifest_before = (self.root / "kstack.json").read_bytes()
        copytree = shutil.copytree

        def fail_copy(source, destination, *args, **kwargs):
            if Path(source) == repo / "skills" / "alpha":
                write(destination / "SKILL.md", "partial copy\n")
                raise OSError("upstream copy failed")
            return copytree(source, destination, *args, **kwargs)

        with patch.object(kstack.shutil, "copytree", side_effect=fail_copy):
            with self.assertRaisesRegex(OSError, "upstream copy failed"):
                kstack.vendor(self.root, self.upstream)

        self.assertEqual((target / "SKILL.md").read_text(), "old skill\n")
        self.assertEqual((target / "UPSTREAM.md").read_text(), "old notice\n")
        self.assertEqual((self.root / "kstack.json").read_bytes(), manifest_before)
        self.assertEqual(sorted(p.name for p in (self.root / "skills").iterdir()), ["alpha", "own"])

    def test_vendor_withdraws_existing_skill_with_restricted_licence(self):
        repo = self.upstream / "example__skills"
        make_repo(repo, {"LICENSE": "Restricted licence", "skills/alpha/SKILL.md": "new skill\n"})
        target = self.root / "skills" / "alpha"
        write(target / "SKILL.md", "old skill\n")
        skill = {"name": "alpha", "source": "example/skills", "path": "skills/alpha"}

        self.assertFalse(kstack.vendor_skill(self.root / "skills", skill, repo))
        self.assertFalse(target.exists())
        self.assertEqual(skill["license"], "unknown")

    def test_vendor_copies_licensed_skills_links_unlicensed_and_prunes(self):
        make_repo(
            self.upstream / "example__skills",
            {
                "LICENSE": MIT_TEXT,
                "skills/group/alpha/SKILL.md": '---\nname: alpha\ndescription: "Say \\"hi\\" | wave."\n---\n',
                "skills/group/alpha/ref.md": "reference\n",
                "skills/gamma/SKILL.md": "---\nname: gamma\ndescription: Write a verdict: yes or no.\n---\n# Body: kept\n",
            },
        )
        make_repo(
            self.upstream / "other__tools",
            {"skills/beta/SKILL.md": "---\nname: beta\ndescription: Beta.\n---\n"},
        )
        self.select_from(
            {
                "alpha": {"source": "example/skills", "skillPath": "skills/group/alpha/SKILL.md"},
                "beta": {"source": "other/tools", "skillPath": "skills/beta/SKILL.md"},
                "gamma": {"source": "example/skills", "skillPath": "skills/gamma/SKILL.md"},
            }
        )
        write(self.root / "skills" / "stale" / "SKILL.md", "---\nname: stale\n---\n")

        copied, link_only, removed = kstack.vendor(self.root, self.upstream)

        self.assertEqual((copied, link_only, removed), (2, ["beta"], ["stale"]))
        alpha = self.root / "skills" / "alpha"
        self.assertTrue((alpha / "ref.md").is_file())
        note = (alpha / "UPSTREAM.md").read_text(encoding="utf-8")
        self.assertIn("[example/skills](https://github.com/example/skills/tree/", note)
        self.assertIn("## Licence: MIT", note)
        self.assertIn("Copyright (c) 2026 Example", note)
        self.assertNotIn("in quotes", note)
        gamma = self.root / "skills" / "gamma"
        self.assertEqual(
            (gamma / "SKILL.md").read_text(encoding="utf-8"),
            '---\nname: gamma\ndescription: "Write a verdict: yes or no."\n---\n# Body: kept\n',
        )
        self.assertIn("`description` value", (gamma / "UPSTREAM.md").read_text(encoding="utf-8"))
        self.assertFalse((self.root / "skills" / "beta").exists())
        self.assertTrue((self.root / "skills" / "own" / "SKILL.md").is_file())
        self.assertFalse((self.root / "skills" / "own" / "UPSTREAM.md").exists())
        licences = {s["name"]: s.get("license") for s in self.manifest()["skills"]}
        self.assertEqual(licences, {"alpha": "MIT", "beta": "none", "gamma": "MIT", "own": None})

        kstack.render(self.root)
        catalog = (self.root / "CATALOG.md").read_text(encoding="utf-8")
        self.assertIn("3 included skills and 1 link-only skill", catalog)
        self.assertIn('| [`alpha`](skills/alpha/) | Upstream | Say "hi" \\| wave. |', catalog)
        self.assertIn("| `beta` (link-only) | Upstream |", catalog)
        self.assertIn("| [`own`](skills/own/) | kstack | Own skill. | kstack | kstack |", catalog)
        readme = (self.root / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("old", readme)
        self.assertIn("| [`own`](skills/own/) | Own skill. | kstack |", readme)
        self.assertLess(readme.index("`alpha`"), readme.index("`own`"))

    def test_first_sentence_skips_short_fragments_and_truncates(self):
        self.assertEqual(kstack.first_sentence("Stop. Then explain the plan again."), "Stop. Then explain the plan again.")
        self.assertEqual(kstack.first_sentence("A long first sentence here. Second."), "A long first sentence here.")
        self.assertTrue(kstack.first_sentence("word " * 60).endswith("..."))


class RepositoryTest(unittest.TestCase):
    def test_in_use_merge_conflict_skill_is_shipped(self):
        # Public pack byte contract: the sanitised installed inventory and
        # Matt Pocock's MIT-licensed upstream commit independently identify
        # this payload. Reject dropping it or substituting another version.
        manifest = kstack.load_manifest(REPO_ROOT)
        skill = next(
            (skill for skill in manifest["skills"] if skill["name"] == "resolving-merge-conflicts"),
            None,
        )
        self.assertIsNotNone(skill, "The installed Matt Pocock skill must remain available")
        self.assertEqual(skill["source"], "mattpocock/skills")
        self.assertEqual(skill["path"], "skills/engineering/resolving-merge-conflicts")
        self.assertEqual(skill["commit"], "81ddacb08b3878d07ac4fa2de60bd8a53bacba5b")
        self.assertEqual(skill["license"], "MIT")
        payload = (REPO_ROOT / "skills" / skill["name"] / "SKILL.md").read_bytes()
        self.assertEqual(
            hashlib.sha256(payload).hexdigest(),
            "c7c9ba81362a786aac05d2223123bf1bd2f8a99c3243a72882ede9c68bedfb24",
        )

    def test_recorded_vendored_licences_keep_their_classification(self):
        manifest = kstack.load_manifest(REPO_ROOT)
        for skill in manifest['skills']:
            if skill['source'] == manifest['repository'] or skill.get('license') not in kstack.REDISTRIBUTABLE:
                continue
            with self.subTest(skill=skill['name']):
                note = (REPO_ROOT / 'skills' / skill['name'] / 'UPSTREAM.md').read_text()
                text = note.split('```text\n', 1)[1].split('\n```', 1)[0]
                self.assertEqual(kstack.detect_license(text), skill['license'])

    def test_skills_folder_matches_manifest(self):
        manifest = kstack.load_manifest(REPO_ROOT)
        own = manifest["repository"]
        listed = set()
        for skill in manifest["skills"]:
            self.assertIsNotNone(kstack.family_for(manifest, skill["source"]), skill["name"])
            folder = REPO_ROOT / "skills" / skill["name"]
            if skill["source"] == own:
                self.assertTrue((folder / "SKILL.md").is_file(), skill["name"])
                self.assertFalse((folder / "UPSTREAM.md").exists(), skill["name"])
                listed.add(skill["name"])
            elif skill.get("license") in kstack.REDISTRIBUTABLE:
                self.assertTrue((folder / "SKILL.md").is_file(), skill["name"])
                self.assertIn(skill["commit"][:7], (folder / "UPSTREAM.md").read_text(encoding="utf-8"))
                listed.add(skill["name"])
            else:
                self.assertFalse(folder.exists(), f"{skill['name']} has no redistributable licence")
        present = {entry.name for entry in (REPO_ROOT / "skills").iterdir()}
        self.assertEqual(present, listed)

    def test_skill_frontmatter_name_matches_folder(self):
        for folder in sorted((REPO_ROOT / "skills").iterdir()):
            with self.subTest(skill=folder.name):
                text = (folder / "SKILL.md").read_text(encoding="utf-8")
                self.assertEqual(kstack.frontmatter_value(text, "name"), folder.name)

    def test_generated_files_are_current(self):
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp)
            for name in ("kstack.json", "README.md", "CATALOG.md"):
                shutil.copy(REPO_ROOT / name, copy / name)
            (copy / "skills").symlink_to(REPO_ROOT / "skills")
            kstack.render(copy)
            for name in ("README.md", "CATALOG.md"):
                self.assertEqual(
                    (copy / name).read_text(encoding="utf-8"),
                    (REPO_ROOT / name).read_text(encoding="utf-8"),
                    f"{name} is stale: run python3 scripts/kstack.py render",
                )


if __name__ == "__main__":
    unittest.main()
