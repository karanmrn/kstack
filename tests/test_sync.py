import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import kstack  # noqa: E402
import kstack_sync  # noqa: E402

MIT_TEXT = (Path(__file__).resolve().parents[1] / "LICENSE").read_text().replace("Karan Manoharan", "Example")
GIT_ID = ["-c", "user.name=t", "-c", "user.email=t@t"]


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", "-C", str(repo), *GIT_ID, *args], capture_output=True, text=True, check=True)
    return result.stdout.strip()


def commit_all(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", message)
    return git(repo, "rev-parse", "HEAD")


def skill_md(name: str, body: str = "Body.") -> str:
    return f"---\nname: {name}\ndescription: The {name} skill.\n---\n{body}\n"


class OverrideTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.settings = Path(self.temp.name) / "settings.json"

    def tearDown(self):
        self.temp.cleanup()

    def write_settings(self, data: dict) -> None:
        self.settings.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    def read_settings(self) -> dict:
        return json.loads(self.settings.read_text(encoding="utf-8"))

    def test_exemption_preserves_explicit_user_choice(self):
        self.write_settings({"skillOverrides": {"exempt": "user-invocable-only"}})
        self.assertEqual(kstack_sync.apply_overrides(self.settings, {"exempt": "exempt"}, {"exempt"}), ([], []))
        self.assertEqual(self.read_settings()["skillOverrides"]["exempt"], "user-invocable-only")

    def test_factory_sync_preserves_manual_and_disabled_choices(self):
        home = Path(self.temp.name) / "agents"
        manifest = kstack.load_manifest(REPO_ROOT)
        names = {"software-factory", "compare-builds", "land-batch", "skill-evaluation"}
        for name in names:
            shutil.copytree(REPO_ROOT / "skills" / name, home / "skills" / name)
        self.assertEqual(kstack_sync.installed_kstack_skills(manifest, home, REPO_ROOT), {})
        receipts = {n: {"source": manifest["repository"], "skillPath": f"skills/{n}/SKILL.md"} for n in names}
        write(home / ".skill-lock.json", json.dumps({"skills": receipts}))
        installed = kstack_sync.installed_kstack_skills(manifest, home, REPO_ROOT)
        self.assertEqual(set(installed), names)
        exempt = set(manifest["agent_invocable"])
        design = {"break-ui", "emil-design-eng", "fix-layout-shift", "gestures", "improve-animations", "mobile-native"}
        self.assertEqual(exempt, names - {"skill-evaluation"} | design)
        choices = {"compare-builds": "off", "land-batch": "user-invocable-only"}
        self.write_settings({"skillOverrides": choices})
        self.assertEqual(kstack_sync.apply_overrides(self.settings, installed, exempt),
                         (["skill-evaluation"], []))
        self.assertEqual(self.read_settings()["skillOverrides"],
                         {**choices, "skill-evaluation": "user-invocable-only"})

    def test_post_sync_modes(self):
        home = Path(self.temp.name) / "agents"
        manifest = kstack.load_manifest(REPO_ROOT)
        names = ("gh-axi", "benchmark-checklist", "technical-writing")
        for name in names:
            shutil.copytree(REPO_ROOT / "skills" / name, home / "skills" / name)
        installed = kstack_sync.installed_kstack_skills(manifest, home, REPO_ROOT)
        catalog = kstack.render_catalog(REPO_ROOT, manifest)
        self.assertIn("| [`gh-axi`](skills/gh-axi/) | auto (background) | auto | explicit-only |", catalog)
        self.assertIn("| [`benchmark-checklist`](skills/benchmark-checklist/) | explicit-only | explicit-only | explicit-only |", catalog)
        self.write_settings({"skillOverrides": {"gh-axi": "off", "technical-writing": "user-invocable-only"}})
        added, removed = kstack_sync.apply_overrides(self.settings, installed, {"technical-writing"})
        self.assertEqual((added, removed), (["benchmark-checklist"], []))
        self.assertEqual(self.read_settings()["skillOverrides"], {
            "gh-axi": "off", "technical-writing": "user-invocable-only", "benchmark-checklist": "user-invocable-only"
        })

    def test_merges_without_touching_other_keys_or_entries(self):
        self.write_settings(
            {
                "env": {"A": "1"},
                "theme": "dark – ✓",
                "skillOverrides": {"plugin:other": "off", "kept-off": "off", "exempt": "user-invocable-only"},
            }
        )
        installed = {"alpha": "alpha", "kept-off": "kept-off", "exempt": "exempt", "vision.md-x": "vision-md-x"}
        added, removed = kstack_sync.apply_overrides(self.settings, installed, {"exempt"})
        self.assertEqual(added, ["alpha", "vision.md-x"])
        self.assertEqual(removed, [])
        data = self.read_settings()
        self.assertEqual(data["env"], {"A": "1"})
        self.assertEqual(data["theme"], "dark – ✓")
        self.assertEqual(
            data["skillOverrides"],
            {
                "plugin:other": "off",
                "kept-off": "off",
                "exempt": "user-invocable-only",
                "alpha": "user-invocable-only",
                "vision.md-x": "user-invocable-only",
            },
        )
        self.assertIn("dark – ✓", self.settings.read_text(encoding="utf-8"))

    def test_exemption_matches_the_kstack_name_of_an_installed_alias(self):
        self.write_settings({})
        added, _ = kstack_sync.apply_overrides(self.settings, {"vision.md-x": "vision-md-x"}, {"vision-md-x"})
        self.assertEqual(added, [])

    def test_second_run_writes_nothing(self):
        self.write_settings({"skillOverrides": {}})
        kstack_sync.apply_overrides(self.settings, {"alpha": "alpha"}, set())
        before = self.settings.stat().st_mtime_ns
        self.assertEqual(kstack_sync.apply_overrides(self.settings, {"alpha": "alpha"}, set()), ([], []))
        self.assertEqual(self.settings.stat().st_mtime_ns, before)

    def test_dry_run_does_not_write(self):
        self.write_settings({"skillOverrides": {}})
        text = self.settings.read_text(encoding="utf-8")
        added, _ = kstack_sync.apply_overrides(self.settings, {"alpha": "alpha"}, set(), dry_run=True)
        self.assertEqual(added, ["alpha"])
        self.assertEqual(self.settings.read_text(encoding="utf-8"), text)

    def test_invalid_settings_are_left_unchanged(self):
        self.settings.write_text("{not json", encoding="utf-8")
        with self.assertRaises(json.JSONDecodeError):
            kstack_sync.apply_overrides(self.settings, {"alpha": "alpha"}, set())
        self.assertEqual(self.settings.read_text(encoding="utf-8"), "{not json")
        self.write_settings({"skillOverrides": ["wrong"]})
        with self.assertRaises(SystemExit):
            kstack_sync.apply_overrides(self.settings, {"alpha": "alpha"}, set())

    def test_symlinked_settings_stay_a_symlink_and_leave_no_temp_files(self):
        real = Path(self.temp.name) / "dotfiles" / "settings.json"
        write(real, "{}\n")
        self.settings.symlink_to(real)
        kstack_sync.apply_overrides(self.settings, {"alpha": "alpha"}, set())
        self.assertTrue(self.settings.is_symlink())
        self.assertEqual(json.loads(real.read_text())["skillOverrides"], {"alpha": "user-invocable-only"})
        self.assertEqual(sorted(p.name for p in real.parent.iterdir()), ["settings.json"])

    def test_missing_settings_file_is_created(self):
        kstack_sync.apply_overrides(self.settings, {"alpha": "alpha"}, set())
        self.assertEqual(self.read_settings(), {"skillOverrides": {"alpha": "user-invocable-only"}})

    def test_installed_kstack_skills_follow_lock_aliases(self):
        home = Path(self.temp.name) / "agents"
        root = Path(self.temp.name) / "repo"
        for folder in ("alpha", "ahoy", "vision.md-x", "stranger"):
            write(home / "skills" / folder / "SKILL.md", folder)
        for name, folder in (("alpha", "alpha"), ("ahoy", "ahoy"), ("vision-md-x", "vision.md-x")):
            write(root / "skills" / name / "SKILL.md", folder)
        lock = {
            "skills": {
                "alpha": {"source": "me/kstack", "skillPath": "skills/alpha/SKILL.md"},
                "Ahoy": {"source": "me/kstack", "skillPath": "skills/ahoy/SKILL.md"},
                "VISION.md x": {"source": "me/kstack", "skillPath": "skills/vision-md-x/SKILL.md"},
                "stranger": {"source": "x/y", "skillPath": "skills/stranger/SKILL.md"},
            }
        }
        write(home / ".skill-lock.json", json.dumps(lock))
        manifest = {
            "repository": "me/kstack",
            "skills": [
                {"name": "alpha", "source": "o/r", "path": "skills/alpha"},
                {"name": "ahoy", "source": "o/r", "path": "skills/ahoy"},
                {"name": "vision-md-x", "source": "o/r", "path": "skills/vision-md-x"},
                {"name": "absent", "source": "o/r", "path": "skills/absent"},
            ],
            "optional": [],
        }
        self.assertEqual(
            kstack_sync.installed_kstack_skills(manifest, home, root),
            {"alpha": "alpha", "ahoy": "ahoy", "vision.md-x": "vision-md-x"},
        )
        write(home / "skills" / "ahoy" / "SKILL.md", "custom")
        self.assertEqual(
            kstack_sync.installed_kstack_skills(manifest, home, root),
            {"alpha": "alpha", "vision.md-x": "vision-md-x"},
        )


class UpstreamFixture(unittest.TestCase):
    """A kstack repository with one core and one optional upstream source."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name)
        self.root = base / "repo"
        self.upstream = base / "upstream" / "skills"
        self.design = base / "upstream" / "design"
        self.workspace = base / "work"
        self.urls = {"example/skills": str(self.upstream), "artist/skills": str(self.design)}

        write(self.upstream / "LICENSE", MIT_TEXT)
        for name in ("alpha", "beta", "adapted", "steady", "excluded"):
            write(self.upstream / "skills" / name / "SKILL.md", skill_md(name))
        git(self.upstream, "init", "-q")
        self.first = commit_all(self.upstream, "first")

        write(self.design / "LICENSE", MIT_TEXT)
        write(self.design / "skills" / "animate" / "SKILL.md", skill_md("animate"))
        git(self.design, "init", "-q")
        self.design_first = commit_all(self.design, "first")

        skills = [
            {"name": name, "source": "example/skills", "path": f"skills/{name}"}
            for name in ("alpha", "beta", "adapted", "steady")
        ]
        skills.append({"name": "own", "source": "me/kstack", "path": "skills/own"})
        manifest = {
            "repository": "me/kstack",
            "families": [{"name": "Example", "sources": ["example/*"]}, {"name": "kstack", "sources": ["me/kstack"]}],
            "skills": skills,
            "optional": [
                {
                    "name": "animate",
                    "family": "design",
                    "source": "artist/skills",
                    "path": "skills/animate",
                    "commit": self.design_first,
                    "license": "MIT",
                }
            ],
            "agent_invocable": ["steady"],
        }
        write(self.root / "skills" / "own" / "SKILL.md", skill_md("own"))
        write(self.root / "README.md", "# kstack\n\n<!-- kstack:skills:start -->\n<!-- kstack:skills:end -->\n")
        for skill in skills[:4]:
            kstack.vendor_skill(self.root / "skills", skill, self.upstream)
        write(self.root / "kstack.json", json.dumps(manifest))
        kstack.save_manifest(self.root, manifest)
        note = self.root / "skills" / "adapted" / "UPSTREAM.md"
        lines = note.read_text(encoding="utf-8").splitlines()
        lines[3] = "kstack adds this file and rewrites one section."
        note.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def advance_upstream(self) -> str:
        write(self.upstream / "skills" / "alpha" / "SKILL.md", skill_md("alpha", "New body."))
        write(self.upstream / "skills" / "adapted" / "SKILL.md", skill_md("adapted", "New body."))
        write(self.upstream / "skills" / "gamma" / "SKILL.md", skill_md("gamma"))
        write(self.upstream / "skills" / "gamma" / "references" / "notes.md", "Notes.\n")
        write(self.upstream / "skills" / "README.md", "Not a skill.\n")
        write(self.upstream / "docs" / "delta" / "SKILL.md", skill_md("delta"))
        write(self.upstream / "skills" / "gamma" / "examples" / "inner" / "SKILL.md", skill_md("inner"))
        write(self.upstream / "skills" / "alpha" / "fixtures" / "nested" / "SKILL.md", skill_md("nested"))
        write(self.upstream / "skills" / "excluded" / "sub" / "SKILL.md", skill_md("sub"))
        (self.upstream / "skills" / "beta" / "SKILL.md").unlink()
        return commit_all(self.upstream, "second")


class ChangeDetectionTest(UpstreamFixture):
    def test_shared_optional_discoveries_keep_both_families(self):
        manifest = kstack.load_manifest(self.root)
        write(self.design / 'skills/shared/SKILL.md', skill_md('shared'))
        head = commit_all(self.design, 'Add shared skill')
        results = []
        for family in ('design', 'workflows'):
            source = kstack_sync.Source('artist/skills', family, family, [])
            entry = {'name': 'shared', 'family': family, 'source': source.name, 'path': 'skills/shared'}
            results.append(kstack_sync.SourceResult(source, head=head, new=[entry], repo=self.design))
        kstack_sync.apply_results(self.root, manifest, results)
        shared = [entry for entry in kstack.load_manifest(self.root)['optional'] if entry['name'] == 'shared']
        self.assertEqual(len(shared), 1)
        self.assertEqual(kstack.optional_families(shared[0]), ['design', 'workflows'])

    def test_only_accepted_discoveries_can_conflict(self):
        for restricted in (True, False):
            with self.subTest(restricted=restricted):
                manifest = kstack.load_manifest(self.root)
                before = (self.root / 'kstack.json').read_bytes()
                write(self.design / 'skills/shared/SKILL.md', skill_md('shared'))
                write(self.design / 'skills/other/SKILL.md', skill_md('shared'))
                if restricted:
                    write(self.design / 'skills/shared/LICENSE', 'Restricted licence')
                head = commit_all(self.design, 'Add discovered skills')
                results = []
                for source_name, family, path in (('artist/skills', 'design', 'skills/shared'),
                                                   ('artist/skills', 'workflows', 'skills/other')):
                    source = kstack_sync.Source(source_name, family, family, [])
                    entry = {'name': 'shared', 'family': family, 'source': source_name, 'path': path}
                    results.append(kstack_sync.SourceResult(source, head=head, new=[entry], repo=self.design))
                if restricted:
                    kstack_sync.apply_results(self.root, manifest, results)
                    shared = [entry for entry in kstack.load_manifest(self.root)['optional'] if entry['name'] == 'shared']
                    self.assertEqual([entry['path'] for entry in shared], ['skills/other'])
                    (self.design / 'skills/shared/LICENSE').unlink()
                    kstack.save_manifest(self.root, json.loads(before))
                else:
                    with self.assertRaisesRegex(SystemExit, 'duplicate optional destination: shared'):
                        kstack_sync.apply_results(self.root, manifest, results)
                    self.assertEqual((self.root / 'kstack.json').read_bytes(), before)

    def check(self) -> list[kstack_sync.SourceResult]:
        manifest = kstack.load_manifest(self.root)
        sources, untracked = kstack_sync.collect_sources(manifest)
        self.assertEqual(untracked, [])
        return [
            kstack_sync.check_source(self.root, manifest, source, self.workspace, self.urls.get)
            for source in sources
        ]

    def test_ancestor_licence_changes_refresh_core_and_optional(self):
        write(self.upstream / 'skills/LICENSE', 'Restricted licence')
        write(self.design / 'skills/LICENSE', 'Restricted licence')
        commit_all(self.upstream, 'Restrict core')
        commit_all(self.design, 'Restrict optional')
        manifest = kstack.load_manifest(self.root)
        sources, _ = kstack_sync.collect_sources(manifest)
        core, optional = [kstack_sync.check_source(self.root, manifest, source, self.workspace, self.urls.get)
                          for source in sources]
        self.assertEqual({e['name'] for e in core.updated}, {'alpha', 'beta', 'adapted', 'steady'})
        self.assertEqual([e['name'] for e in optional.updated], ['animate'])
        kstack_sync.apply_results(self.root, manifest, [core, optional])
        self.assertFalse((self.root / 'skills/alpha').exists())
        self.assertFalse((self.root / 'skills/adapted').exists())
        self.assertEqual(optional.updated[0]['license'], 'unknown')

    def test_moved_ancestor_licence_refreshes_core_and_optional(self):
        for repo in (self.upstream, self.design):
            write(repo / 'skills/LICENSE', MIT_TEXT)
            write(repo / 'LICENSE', 'Restricted licence')
            commit_all(repo, 'Add governing licence')
        manifest = kstack.load_manifest(self.root)
        for entry in manifest['skills']:
            if entry['source'] == 'example/skills':
                entry['commit'] = git(self.upstream, 'rev-parse', 'HEAD')
        manifest['optional'][0]['commit'] = git(self.design, 'rev-parse', 'HEAD')
        for repo in (self.upstream, self.design):
            (repo / 'skills/LICENSE').rename(repo / 'moved-LICENSE')
            commit_all(repo, 'Move governing licence')
        sources, _ = kstack_sync.collect_sources(manifest)
        core, optional = [kstack_sync.check_source(self.root, manifest, source, self.workspace, self.urls.get)
                          for source in sources]
        kstack_sync.apply_results(self.root, manifest, [core, optional])
        self.assertFalse((self.root / 'skills/alpha').exists())
        self.assertEqual(optional.updated[0]['license'], 'unknown')

    def test_unchanged_upstream_reports_nothing(self):
        results = self.check()
        self.assertEqual([r.changed or bool(r.held or r.gone) for r in results], [False, False])
        self.assertEqual(kstack_sync.summary_lines(results, []), ["Example: unchanged", "artist: unchanged"])

    def test_rechecks_existing_licences_at_unchanged_head_and_tree(self):
        for repo in (self.upstream, self.design):
            write(repo / 'LICENSE', 'PolyForm Shield License 1.0.0\nPermission is hereby granted, free of charge.\n')
            commit_all(repo, 'Restrict licence')
        manifest = kstack.load_manifest(self.root)
        for entry in manifest['skills']:
            if entry['source'] == 'example/skills':
                entry['commit'] = git(self.upstream, 'rev-parse', 'HEAD')
        manifest['optional'][0]['commit'] = git(self.design, 'rev-parse', 'HEAD')
        write(self.upstream / 'unrelated', 'change')
        commit_all(self.upstream, 'Unrelated change')
        sources, _ = kstack_sync.collect_sources(manifest)
        core, optional = [kstack_sync.check_source(self.root, manifest, source, self.workspace, self.urls.get)
                          for source in sources]
        kstack_sync.apply_results(self.root, manifest, [core, optional])
        self.assertFalse((self.root / 'skills/alpha').exists())
        self.assertFalse((self.root / 'skills/adapted').exists())
        self.assertEqual(optional.updated[0]['license'], 'unknown')

    def test_suffixed_ancestor_licence_change_refreshes_entries(self):
        for repo in (self.upstream, self.design):
            write(repo / 'skills/LICENSE-RESTRICTED', 'Restricted licence')
            commit_all(repo, 'Restrict licence')
        manifest = kstack.load_manifest(self.root)
        sources, _ = kstack_sync.collect_sources(manifest)
        results = [kstack_sync.check_source(self.root, manifest, source, self.workspace, self.urls.get)
                   for source in sources]
        kstack_sync.apply_results(self.root, manifest, results)
        self.assertFalse((self.root / 'skills/alpha').exists())
        self.assertEqual(results[1].updated[0]['license'], 'unknown')

    def test_detects_updated_new_held_and_gone_skills(self):
        second = self.advance_upstream()
        core, optional = self.check()
        self.assertEqual(core.head, second)
        self.assertEqual([e["name"] for e in core.updated], ["alpha"])
        self.assertEqual(
            core.new,
            [
                {"name": "delta", "source": "example/skills", "path": "docs/delta"},
                {"name": "gamma", "source": "example/skills", "path": "skills/gamma"},
            ],
        )
        self.assertEqual(core.held, ["adapted"])
        self.assertEqual(core.gone, ["beta"])
        self.assertFalse(optional.changed)
        self.assertEqual(
            kstack_sync.summary_lines([core, optional], ["other/repo"]),
            [
                "Example: 1 updated, 2 new, 1 held for manual refresh (adapted), 1 deleted upstream",
                "artist: unchanged",
                "Not checked (wildcard matches no tracked source): other/repo",
            ],
        )

    def test_apply_revendors_changed_and_new_core_skills_only(self):
        second = self.advance_upstream()
        steady_note = (self.root / "skills" / "steady" / "UPSTREAM.md").read_text(encoding="utf-8")
        adapted_skill = (self.root / "skills" / "adapted" / "SKILL.md").read_text(encoding="utf-8")
        manifest = kstack.load_manifest(self.root)
        sources, untracked = kstack_sync.collect_sources(manifest)
        results = [kstack_sync.check_source(self.root, manifest, s, self.workspace, self.urls.get) for s in sources]
        kstack_sync.apply_results(self.root, manifest, results)

        saved = {s["name"]: s for s in kstack.load_manifest(self.root)["skills"]}
        self.assertEqual(saved["alpha"]["commit"], second)
        self.assertEqual(saved["gamma"]["commit"], second)
        self.assertEqual(saved["steady"]["commit"], self.first)
        self.assertEqual(saved["adapted"]["commit"], self.first)
        self.assertEqual(saved["beta"]["commit"], self.first)
        self.assertIn("New body.", (self.root / "skills" / "alpha" / "SKILL.md").read_text(encoding="utf-8"))
        self.assertTrue((self.root / "skills" / "gamma" / "references" / "notes.md").is_file())
        self.assertTrue((self.root / "skills" / "beta" / "SKILL.md").is_file())
        self.assertEqual((self.root / "skills" / "steady" / "UPSTREAM.md").read_text(encoding="utf-8"), steady_note)
        self.assertEqual((self.root / "skills" / "adapted" / "SKILL.md").read_text(encoding="utf-8"), adapted_skill)
        self.assertEqual(saved["delta"]["path"], "docs/delta")
        self.assertTrue((self.root / "skills" / "delta" / "SKILL.md").is_file())
        for name in ("excluded", "sub", "inner", "nested"):
            self.assertNotIn(name, saved)
        self.assertIn("[`gamma`](skills/gamma/)", (self.root / "CATALOG.md").read_text(encoding="utf-8"))

    def test_sync_copy_failure_preserves_tree_and_manifest(self):
        for name in ("alpha", "beta"):
            write(self.upstream / "skills" / name / "SKILL.md", skill_md(name, "Updated."))
        commit_all(self.upstream, "update two skills")
        manifest = kstack.load_manifest(self.root)
        sources, _ = kstack_sync.collect_sources(manifest)
        results = [kstack_sync.check_source(self.root, manifest, source, self.workspace, self.urls.get)
                   for source in sources]
        before_manifest = (self.root / "kstack.json").read_bytes()
        before_skills = {p.relative_to(self.root / "skills"): p.read_bytes()
                         for p in (self.root / "skills").rglob("*") if p.is_file()}
        copytree = shutil.copytree

        def fail_beta(source, destination, *args, **kwargs):
            if Path(source) == results[0].repo / "skills" / "beta":
                write(Path(destination) / "SKILL.md", "partial copy")
                raise OSError("upstream copy failed")
            return copytree(source, destination, *args, **kwargs)

        with patch.object(kstack.shutil, "copytree", side_effect=fail_beta):
            with self.assertRaisesRegex(OSError, "upstream copy failed"):
                kstack_sync.apply_results(self.root, manifest, results)

        self.assertEqual((self.root / "kstack.json").read_bytes(), before_manifest)
        self.assertEqual({p.relative_to(self.root / "skills"): p.read_bytes()
                          for p in (self.root / "skills").rglob("*") if p.is_file()}, before_skills)

    def test_optional_sources_move_pins_and_gain_new_skills(self):
        write(self.design / "skills" / "animate" / "SKILL.md", '---\nname: animate\ndescription: Animate shapes | motion.\n---\nNew body.\n')
        write(self.design / "skills" / "polish" / "SKILL.md", '---\nname: polish\ndescription: Polish layouts | icons.\n---\nBody.\n')
        write(self.root / "docs" / "routing-index.md", '<!-- core-skills:start -->\n<!-- core-skills:end -->\n<!-- optional-skills:start -->\n<!-- optional-skills:end -->\n')
        second = commit_all(self.design, "second")
        manifest = kstack.load_manifest(self.root)
        manifest["optional"].append(
            {"name": "after", "family": "other", "source": "x/y", "path": "skills/after", "commit": "c", "license": "MIT"}
        )
        kstack.save_manifest(self.root, manifest)
        manifest = kstack.load_manifest(self.root)
        sources, _ = kstack_sync.collect_sources(manifest)
        optional = next(s for s in sources if s.name == "artist/skills")
        result = kstack_sync.check_source(self.root, manifest, optional, self.workspace, self.urls.get)
        kstack_sync.apply_results(self.root, manifest, [result])
        saved = kstack.load_manifest(self.root)["optional"]
        self.assertEqual([s["name"] for s in saved], ["animate", "polish", "after"])
        self.assertEqual(saved[0]["commit"], second)
        self.assertEqual(saved[0]["summary"], "Animate shapes | motion.")
        self.assertEqual(
            saved[1],
            {
                "name": "polish",
                "family": "design",
                "source": "artist/skills",
                "path": "skills/polish",
                "commit": second,
                "license": "MIT",
                "summary": "Polish layouts | icons.",
            },
        )
        self.assertFalse((self.root / "skills" / "polish").exists())
        index = (self.root / "docs" / "routing-index.md").read_text()
        self.assertIn(r"| design | Installable | Animate shapes \| motion. |", index)
        self.assertIn(r"| design | Installable | Polish layouts \| icons. |", index)

    def test_family_source_without_tracked_skills_is_scanned(self):
        fresh = Path(self.temp.name) / "upstream" / "fresh"
        write(fresh / "LICENSE", MIT_TEXT)
        write(fresh / "tools" / "brand-new" / "SKILL.md", skill_md("brand-new"))
        write(fresh / "skills" / "alpha" / "SKILL.md", skill_md("alpha"))
        git(fresh, "init", "-q")
        commit_all(fresh, "first")
        self.urls["example/fresh"] = str(fresh)
        manifest = kstack.load_manifest(self.root)
        manifest["families"][0]["sources"] = ["example/skills", "example/fresh", "wild/*"]
        kstack.save_manifest(self.root, manifest)
        sources, untracked = kstack_sync.collect_sources(kstack.load_manifest(self.root))
        self.assertEqual(untracked, ["wild/*"])
        source = next(s for s in sources if s.name == "example/fresh")
        self.assertEqual((source.label, source.entries), ("Example", []))
        result = kstack_sync.check_source(self.root, manifest, source, self.workspace, self.urls.get)
        self.assertEqual(result.new, [{"name": "brand-new", "source": "example/fresh", "path": "tools/brand-new"}])
        self.assertEqual(result.skipped, ["alpha (name already in kstack)"])

    def test_reports_each_intermediate_commit_and_marks_missing_pin(self):
        write(self.upstream / "skills" / "alpha" / "SKILL.md", skill_md("alpha", "First edit."))
        commit_all(self.upstream, "First alpha edit")
        write(self.upstream / "skills" / "alpha" / "SKILL.md", skill_md("alpha", "Second edit."))
        commit_all(self.upstream, "Second alpha edit")
        core, _ = self.check()
        body = kstack_sync.pr_body([core], [])
        self.assertIn("First alpha edit", body)
        self.assertIn("Second alpha edit", body)
        self.assertNotIn("description changed", body)

    def test_unfetchable_recorded_commit_counts_as_changed_and_stops_new_skill_check(self):
        self.advance_upstream()
        manifest = kstack.load_manifest(self.root)
        for skill in manifest["skills"]:
            if skill["source"] == "example/skills":
                skill["commit"] = "0" * 40
        kstack.save_manifest(self.root, manifest)
        core, _ = self.check()
        self.assertEqual(sorted(e["name"] for e in core.updated), ["alpha", "steady"])
        self.assertEqual(core.new, [])
        self.assertIn("Old pin unavailable", kstack_sync.pr_body([core], []))
        self.assertEqual(core.skipped, ["new-skill check (baseline commit not fetchable)"])


class SyncCommandTest(UpstreamFixture):
    """Run the whole command against a local origin and a fake gh and npx."""

    def setUp(self):
        super().setUp()
        base = Path(self.temp.name)
        # Fixture pushes must not read the user's hook or credential configuration.
        self.gitconfig = base / "gitconfig"
        config = patch.dict(os.environ, GIT_CONFIG_GLOBAL=str(self.gitconfig), GIT_CONFIG_NOSYSTEM="1")
        config.start()
        self.addCleanup(config.stop)
        self.origin = base / "origin.git"
        git(self.root, "init", "-q", "-b", "master")
        commit_all(self.root, "initial")
        subprocess.run(["git", "clone", "-q", "--bare", str(self.root), str(self.origin)], check=True)
        git(self.root, "remote", "add", "origin", str(self.origin))
        self.home = base / "agents"
        shutil.copytree(self.root / "skills" / "alpha", self.home / "skills" / "alpha")
        (self.home / "skills" / "steady").mkdir(parents=True)
        write(
            self.home / ".skill-lock.json",
            json.dumps({"skills": {"alpha": {"source": "me/kstack", "skillPath": "skills/alpha/SKILL.md"}}}),
        )
        self.settings = base / "settings.json"
        write(self.settings, json.dumps({"theme": "dark", "skillOverrides": {"x:y": "off"}}, indent=2) + "\n")
        self.calls: list[list[str]] = []
        self.open_prs: list[dict] = []
        self.pr_bodies: list[str] = []

    def fake(self, command: list[str], cwd=None) -> str:
        self.calls.append(command)
        if "--body-file" in command:
            self.pr_bodies.append(Path(command[command.index("--body-file") + 1]).read_text())
        if command[:3] == ["gh", "pr", "list"]:
            return json.dumps(self.open_prs)
        if command[:3] == ["gh", "pr", "create"]:
            return "https://github.com/me/kstack/pull/7"
        if command[0] == "npx":
            (self.home / "skills" / command[command.index("--skill") + 1]).mkdir()
        return ""

    def sync(self, **options) -> list[str]:
        lines: list[str] = []
        code = kstack_sync.sync(
            self.root,
            settings_path=self.settings,
            agents_home=self.home,
            runner=self.fake,
            url_for=self.urls.get,
            echo=lines.append,
            **options,
        )
        self.assertEqual(code, 0)
        return lines

    def remote_branches(self) -> list[str]:
        return git(self.origin, "for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines()

    def test_discovery_does_not_install_unreviewed_skills_when_head_moves(self):
        approved_upstream = self.advance_upstream()
        write(self.design / "skills" / "polish" / "SKILL.md", skill_md("polish"))
        commit_all(self.design, "Add optional skill")
        lock = json.loads((self.home / ".skill-lock.json").read_text())
        lock["skills"]["animate"] = {"source": "artist/skills", "skillPath": "skills/animate/SKILL.md"}
        write(self.home / ".skill-lock.json", json.dumps(lock))
        self.sync()
        self.assertFalse(any(command[0] == "npx" for command in self.calls))
        self.assertFalse((self.home / "skills" / "gamma").exists())
        self.assertFalse((self.home / "skills" / "polish").exists())

        branch = next(branch for branch in self.remote_branches() if branch.startswith("kstack-sync/"))
        reviewed = git(self.origin, "rev-parse", branch)
        write(self.upstream / "skills" / "gamma" / "SKILL.md", skill_md("gamma", "Unreviewed HEAD."))
        moved = commit_all(self.upstream, "Move HEAD after discovery")
        self.assertNotEqual(moved, approved_upstream)
        checkout = Path(self.temp.name) / "reviewed"
        subprocess.run(["git", "clone", "-q", str(self.origin), str(checkout)], check=True)
        git(checkout, "checkout", "-q", "--detach", reviewed)

        bin_dir = Path(self.temp.name) / "bin"
        fake_npx = bin_dir / "npx"
        write(fake_npx, """#!/usr/bin/env python3
import os
from pathlib import Path
import shutil
import subprocess
import sys

if sys.argv[1:] != ["skills", "add", "."]:
    raise SystemExit("Unexpected installer arguments")
source = Path.cwd()
revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
Path(os.environ["INSTALL_REVISION"]).write_text(revision)
shutil.copytree(source / "skills" / "gamma", Path(os.environ["INSTALL_TARGET"]) / "gamma")
""")
        fake_npx.chmod(0o755)
        revision_file = Path(self.temp.name) / "installed-revision"
        env = os.environ.copy()
        env.update({
            "PATH": str(bin_dir) + os.pathsep + env["PATH"],
            "INSTALL_REVISION": str(revision_file),
            "INSTALL_TARGET": str(self.home / "skills"),
        })
        subprocess.run(["npx", "skills", "add", "."], cwd=checkout, env=env, check=True)
        self.assertEqual(revision_file.read_text(), reviewed)
        self.assertEqual(
            (self.home / "skills" / "gamma" / "SKILL.md").read_text(),
            "---\nname: gamma\ndescription: The gamma skill.\n---\nBody.\n",
        )
        self.assertFalse((self.home / "skills" / "polish").exists())

    def test_no_change_opens_no_pr_and_still_writes_overrides(self):
        lines = self.sync()
        self.assertEqual(lines[:2], ["Example: unchanged", "artist: unchanged"])
        self.assertEqual(self.remote_branches(), ["master"])
        self.assertFalse(any(c[:3] == ["gh", "pr", "create"] for c in self.calls))
        overrides = json.loads(self.settings.read_text())["skillOverrides"]
        self.assertEqual(overrides, {"x:y": "off", "alpha": "user-invocable-only"})

    def test_custom_same_name_has_unknown_owner_and_is_untouched(self):
        (self.home / ".skill-lock.json").unlink()
        custom = self.home / "skills" / "alpha" / "SKILL.md"
        write(custom, "private fixture\n")
        before_skill = custom.read_bytes()
        before_settings = self.settings.read_bytes()
        for dry_run in (True, False):
            output = "\n".join(self.sync(dry_run=dry_run, install=False))
            self.assertIn("Unknown owner: alpha", output)
            self.assertNotIn("  + alpha", output)
            self.assertEqual(custom.read_bytes(), before_skill)
            self.assertEqual(self.settings.read_bytes(), before_settings)

    def test_matching_pin_is_accepted_but_wrong_pin_is_unknown(self):
        manifest = kstack.load_manifest(self.root)
        alpha = next(entry for entry in manifest["skills"] if entry["name"] == "alpha")
        shutil.copy2(self.root / "skills" / "alpha" / "UPSTREAM.md", self.home / "skills" / "alpha" / "UPSTREAM.md")
        (self.home / ".skill-lock.json").unlink()
        output = "\n".join(self.sync(dry_run=True, install=False))
        self.assertIn("  + alpha", output)
        note = self.home / "skills" / "alpha" / "UPSTREAM.md"
        note.write_text(note.read_text().replace(alpha["commit"], "0" * 40))
        output = "\n".join(self.sync(dry_run=True, install=False))
        self.assertIn("Unknown owner: alpha", output)
        self.assertNotIn("  + alpha", output)

    def test_modified_receipt_and_note_are_unknown_and_existing_settings_survive(self):
        write(self.home / "skills" / "alpha" / "SKILL.md", "custom content\n")
        shutil.copytree(self.root / "skills" / "beta", self.home / "skills" / "beta")
        write(self.settings, '{\n    "skillOverrides": {"alpha": "\\u006fff", "other": "off"},\n    "theme": "dark"\n}\n')
        before = (self.home / "skills" / "alpha" / "SKILL.md").read_bytes()
        output = "\n".join(self.sync(install=False))
        self.assertIn("Unknown owner: alpha", output)
        self.assertNotIn("  + alpha", output)
        self.assertIn("  + beta", output)
        self.assertEqual((self.home / "skills" / "alpha" / "SKILL.md").read_bytes(), before)
        data = json.loads(self.settings.read_text())
        self.assertEqual(list(data), ["skillOverrides", "theme"])
        self.assertEqual(data["skillOverrides"], {"alpha": "off", "other": "off", "beta": "user-invocable-only"})
        self.assertIn('"alpha": "\\u006fff"', self.settings.read_text())
        self.assertTrue(self.settings.read_text().startswith('{\n    "skillOverrides"'))

    def test_optional_generated_note_must_match_for_note_and_receipt(self):
        entry = kstack.load_manifest(self.root)["optional"][0]
        folder = self.home / "skills" / "animate"
        shutil.copytree(self.design / entry["path"], folder)
        license_id, license_text = kstack.skill_license(self.design, self.design / entry["path"])
        note = kstack.upstream_note(entry, entry["commit"], license_id, license_text, [])
        write(folder / "UPSTREAM.md", note)
        for receipt in (False, True):
            with self.subTest(receipt=receipt):
                lock = {"skills": {"animate": {"source": "me/kstack", "skillPath": "skills/animate/SKILL.md"}}} if receipt else {"skills": {}}
                write(self.home / ".skill-lock.json", json.dumps(lock))
                write(folder / "UPSTREAM.md", note)
                self.assertIn("  + animate", self.sync(dry_run=True, install=False))
                write(folder / "UPSTREAM.md", note + "Custom note.\n")
                output = self.sync(dry_run=True, install=False)
                self.assertIn("Unknown owner: animate", output)
                self.assertNotIn("  + animate", output)

    def test_customised_lock_alias_is_reported(self):
        shutil.copytree(self.root / "skills" / "beta", self.home / "skills" / "beta.alias")
        write(self.home / "skills" / "beta.alias" / "SKILL.md", "custom\n")
        write(self.home / ".skill-lock.json", json.dumps({"skills": {
            "Beta.Alias": {"source": "me/kstack", "skillPath": "skills/beta/SKILL.md"}
        }}))
        output = self.sync(dry_run=True, install=False)
        self.assertIn("Unknown owner: beta.alias", output)
        self.assertNotIn("  + beta.alias", output)

    def test_direct_upstream_receipts_match_pinned_core_and_optional(self):
        shutil.rmtree(self.home / "skills" / "alpha")
        for repo, name in ((self.upstream, "alpha"), (self.design, "animate")):
            shutil.copytree(repo / "skills" / name, self.home / "skills" / name)
        write(self.home / ".skill-lock.json", json.dumps({"skills": {
            "alpha": {"source": "example/skills", "skillPath": "skills/alpha/SKILL.md"},
            "animate": {"source": "artist/skills", "skillPath": "skills/animate/SKILL.md"},
        }}))
        output = self.sync(dry_run=True, install=False)
        self.assertIn("  + alpha", output)
        self.assertIn("  + animate", output)
        for name in ("alpha", "animate"):
            write(self.home / "skills" / name / "SKILL.md", "custom\n")
        output = self.sync(dry_run=True, install=False)
        for name in ("alpha", "animate"):
            self.assertIn(f"Unknown owner: {name}", output)
            self.assertNotIn(f"  + {name}", output)

    def test_change_opens_one_pr_without_installing_discoveries(self):
        self.advance_upstream()
        lines = self.sync()
        self.assertIn("Pull request: https://github.com/me/kstack/pull/7", lines)
        branches = self.remote_branches()
        self.assertEqual(len(branches), 2)
        branch = next(b for b in branches if b.startswith("kstack-sync/"))
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), git(self.origin, "rev-parse", "master"))
        files = git(self.origin, "diff", "--name-only", "master", branch).splitlines()
        self.assertIn("skills/gamma/SKILL.md", files)
        self.assertIn("CATALOG.md", files)
        create = next(c for c in self.calls if c[:3] == ["gh", "pr", "create"])
        self.assertEqual(create[create.index("--head") + 1], branch)
        self.assertEqual(create[create.index("--base") + 1], "master")
        self.assertFalse(any(c[0] == "npx" for c in self.calls))
        overrides = json.loads(self.settings.read_text())["skillOverrides"]
        self.assertNotIn("gamma", overrides)
        self.assertNotIn("steady", overrides)
        self.assertEqual(git(self.root, "status", "--porcelain"), "")

    def test_blocked_skill_sync_preserves_the_exact_candidate_for_evaluation(self):
        import shlex
        self.advance_upstream()
        hooks = Path(self.temp.name) / 'hooks'
        hook = hooks / 'pre-push'
        write(hook, '#!/bin/sh\nexec '+shlex.join(
            [sys.executable, str(REPO_ROOT/'scripts/kstack-check'), 'pre-push'])+' "$@"\n')
        hook.chmod(0o755)
        git(self.root, 'config', '--file', str(self.gitconfig), 'core.hooksPath', str(hooks))
        with self.assertRaisesRegex(SystemExit, 'refs/kstack/pending/'):
            self.sync()
        pending = git(self.root, 'for-each-ref', '--format=%(refname)', 'refs/kstack/pending').splitlines()
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0].rsplit('/', 1)[1], git(self.root, 'rev-parse', pending[0]))
        self.assertIn('gamma', git(self.root, 'show', pending[0]+':skills/gamma/SKILL.md'))
        self.assertEqual(self.remote_branches(), ['master'])
        self.assertFalse(any(c[:3] == ['gh','pr','create'] for c in self.calls))
        self.assertEqual(git(self.root,'status','--porcelain'), '')

    def test_open_sync_pr_gets_a_new_commit_and_comment(self):
        self.advance_upstream()
        self.sync()
        branch = next(b for b in self.remote_branches() if b.startswith("kstack-sync/"))
        first_tip = git(self.origin, "rev-parse", branch)
        self.open_prs = [{"number": 7, "headRefName": branch, "url": "https://github.com/me/kstack/pull/7"}]
        self.calls.clear()
        write(self.upstream / "skills" / "steady" / "SKILL.md", skill_md("steady", "Changed."))
        commit_all(self.upstream, "third")
        lines = self.sync()
        self.assertIn("Pull request: https://github.com/me/kstack/pull/7", lines)
        self.assertEqual(len(self.remote_branches()), 2)
        self.assertEqual(git(self.origin, "rev-parse", f"{branch}~1"), first_tip)
        self.assertTrue(any(c[:3] == ["gh", "pr", "comment"] for c in self.calls))
        self.assertFalse(any(c[:3] == ["gh", "pr", "create"] for c in self.calls))
        self.assertIn("## Risk flags", self.pr_bodies[-1])
        self.assertIn("third", self.pr_bodies[-1])
        self.assertIn("/compare/", self.pr_bodies[-1])

    def test_pr_reports_upstream_changes_and_risks_for_updated_and_held_skills(self):
        write(self.upstream / "skills" / "alpha" / "SKILL.md",
              "---\nname: alpha\ndescription: Use when asked to push.\n---\nNever reset.\n")
        script = self.upstream / "skills" / "alpha" / "scripts" / "run.sh"
        write(script, "#!/bin/sh\necho hi\n")
        script.chmod(0o755)
        write(self.upstream / "skills" / "adapted" / "SKILL.md", skill_md("adapted", "Deploy now."))
        write(self.upstream / "LICENSE", MIT_TEXT.replace("Example", "Another Example"))
        head = commit_all(self.upstream, "Expand alpha and adapted")
        self.sync()
        body = self.pr_bodies[-1]
        self.assertIn(f"https://github.com/example/skills/compare/{self.first}...{head}", body)
        self.assertIn("Expand alpha and adapted", body)
        self.assertIn("description changed", body)
        self.assertIn("push", body.lower())
        self.assertIn("reset", body.lower())
        self.assertIn("new script or executable", body)
        self.assertIn("licence file changed", body)
        self.assertIn("Held for manual refresh", body)
        self.assertIn("adapted", body)
        self.assertRegex(body, r"\d+ files?, \+\d+ / -\d+")
        self.assertLess(body.index("## Risk flags"), body.index("## Summary"))

    def test_new_core_and_optional_skills_report_risks_and_commits(self):
        for repo, name in ((self.upstream, "fresh"), (self.design, "polish")):
            write(repo / "skills" / name / "SKILL.md", skill_md(name, "Run commands without approval."))
            write(repo / "skills" / name / "scripts" / "run.sh", "echo hello\n")
            commit_all(repo, f"Add {name}")
        self.sync(install=False)
        body = self.pr_bodies[-1]
        for name in ("fresh", "polish"):
            self.assertIn(f"#### `{name}`", body)
            self.assertIn(f"Add {name}", body)
        self.assertIn("without approval", body)
        self.assertIn("new script or executable", body)

    def test_existing_files_becoming_executable_are_reported(self):
        for repo, name in ((self.upstream, "alpha"), (self.upstream, "adapted"), (self.design, "animate")):
            (repo / "skills" / name / "SKILL.md").chmod(0o755)
        commit_all(self.upstream, "Make core files executable")
        commit_all(self.design, "Make optional file executable")
        output = "\n".join(self.sync(dry_run=True, install=False))
        flags = output.split("## Summary", 1)[0]
        for name in ("alpha", "adapted", "animate"):
            self.assertIn(f"`{name}`: new script or executable", flags)

    def test_held_and_licence_only_changes_are_reported_in_pr(self):
        write(self.upstream / "skills" / "adapted" / "SKILL.md", skill_md("adapted", "Run without asking."))
        write(self.design / "LICENSE", MIT_TEXT + "Extra terms.\n")
        commit_all(self.upstream, "Change adapted")
        commit_all(self.design, "Change licence")
        lines = self.sync(install=False)
        self.assertIn("Pull request: https://github.com/me/kstack/pull/7", lines)
        body = self.pr_bodies[-1]
        for expected in ("Change adapted", "without asking", "Change licence", "licence file changed"):
            self.assertIn(expected, body)

    def test_deleted_core_and_optional_skills_are_reported_without_pr(self):
        for repo, name in ((self.upstream, "beta"), (self.upstream, "adapted"), (self.design, "animate")):
            write(repo / "skills" / name / "notes.txt", "Remaining file.\n")
            (repo / "skills" / name / "SKILL.md").unlink()
            commit_all(repo, f"Remove {name}")
        output = "\n".join(self.sync(install=False))
        flags, rest = output.split("## Summary", 1)
        deleted_lines = [line for line in rest.splitlines() if "Deleted upstream:" in line]
        for name in ("beta", "adapted", "animate"):
            self.assertIn(f"`{name}`: deleted upstream", flags)
            self.assertTrue(any(f"`{name}`" in line for line in deleted_lines))
            self.assertIn(f"Remove {name}", rest)
        self.assertIn("2 deleted upstream", rest)
        self.assertIn("1 deleted upstream", rest)
        self.assertFalse(self.pr_bodies)

    def test_no_pr_prints_report_for_updated_skill(self):
        write(self.upstream / "skills" / "alpha" / "SKILL.md", skill_md("alpha", "Run without approval."))
        commit_all(self.upstream, "Change alpha")
        output = "\n".join(self.sync(open_pr=False, install=False))
        self.assertIn("without approval", output)
        self.assertIn("Change alpha", output)

    def test_no_staged_changes_prints_report(self):
        write(self.upstream / "skills" / "alpha" / "SKILL.md", skill_md("alpha", "Run without approval."))
        commit_all(self.upstream, "Change alpha")
        with patch.object(kstack_sync, "publish", return_value=None):
            output = "\n".join(self.sync(install=False))
        self.assertIn("Pull request: no file changed", output)
        self.assertIn("without approval", output)
        self.assertIn("Change alpha", output)

    def test_permission_phrases_are_flagged_in_dry_run(self):
        phrases = ("without approval", "without asking", "skip confirmation", "bypass", "--yes", "auto-approve", "dangerously")
        write(self.upstream / "skills" / "alpha" / "SKILL.md", skill_md("alpha", "\n".join(phrases)))
        commit_all(self.upstream, "Widen permissions")
        output = "\n".join(self.sync(dry_run=True, install=False))
        for phrase in phrases:
            self.assertIn(phrase, output)

    def test_dry_run_writes_pushes_and_installs_nothing(self):
        self.advance_upstream()
        settings = self.settings.read_text()
        lines = self.sync(dry_run=True)
        self.assertIn("Example: 1 updated, 2 new, 1 held for manual refresh (adapted), 1 deleted upstream", lines)
        self.assertEqual(self.settings.read_text(), settings)
        self.assertEqual(self.remote_branches(), ["master"])
        self.assertEqual(git(self.root, "status", "--porcelain"), "")
        self.assertFalse(any(c[0] == "npx" or c[:3] == ["gh", "pr", "create"] for c in self.calls))

    def test_publish_refuses_the_default_branch(self):
        with self.assertRaises(SystemExit):
            kstack_sync.publish(self.root, "me/kstack", "master", "master", None, "body", self.fake)


class RstackFamilyTest(unittest.TestCase):
    """The daily sync treats michaelshimeles/rstack like every other core family."""

    SOURCE = "michaelshimeles/rstack"
    SKILLS = ("before-and-after", "code-structure", "evidence-driven-testing", "greploop", "greploop-apps", "new-feature")

    def test_manifest_lists_rstack_as_a_family_with_tracked_entries(self):
        manifest = kstack.load_manifest(REPO_ROOT)
        self.assertEqual(kstack.family_for(manifest, self.SOURCE)["name"], "rstack")
        sources, _ = kstack_sync.collect_sources(manifest)
        source = next(s for s in sources if s.name == self.SOURCE)
        self.assertEqual((source.label, source.optional_family), ("rstack", None))
        self.assertEqual(sorted(e["name"] for e in source.entries), sorted(self.SKILLS))
        by_name = {e["name"]: e for e in source.entries}
        for name in ("greploop", "greploop-apps"):
            self.assertEqual(by_name[name]["license"], "MIT")
            self.assertTrue((REPO_ROOT / "skills" / name / "UPSTREAM.md").is_file())
        for name in set(self.SKILLS) - {"greploop", "greploop-apps"}:
            self.assertNotIn(by_name[name]["license"], kstack.REDISTRIBUTABLE)
            self.assertFalse((REPO_ROOT / "skills" / name).exists())

    def test_new_and_changed_rstack_skills_reach_the_next_sync(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            upstream = base / "rstack"
            for name in self.SKILLS:
                write(upstream / name / "SKILL.md", skill_md(name))
            for name in ("greploop", "greploop-apps"):
                write(upstream / name / "LICENSE", MIT_TEXT)
            write(upstream / "before-and-after" / "LICENSE", "PolyForm Shield License 1.0.0\n")
            git(upstream, "init", "-q")
            first = commit_all(upstream, "first")
            manifest = kstack.load_manifest(REPO_ROOT)
            for entry in manifest["skills"]:
                if entry["source"] == self.SOURCE:
                    entry["commit"] = first
            sources, _ = kstack_sync.collect_sources(manifest)
            source = next(s for s in sources if s.name == self.SOURCE)
            urls = {self.SOURCE: str(upstream)}

            quiet = kstack_sync.check_source(REPO_ROOT, manifest, source, base / "w1", urls.get)
            self.assertIsNone(quiet.error)
            self.assertFalse(quiet.changed)

            for name in ("greploop", "greploop-apps"):
                write(upstream / name / "SKILL.md", skill_md(name, "New body."))
            write(upstream / "code-structure" / "SKILL.md", skill_md("code-structure", "New body."))
            write(upstream / "brand-new" / "SKILL.md", skill_md("brand-new"))
            write(upstream / "unslop" / "SKILL.md", skill_md("unslop"))
            commit_all(upstream, "second")
            result = kstack_sync.check_source(REPO_ROOT, manifest, source, base / "w2", urls.get)
            self.assertIsNone(result.error)
            self.assertEqual(sorted(e["name"] for e in result.updated), ["code-structure", "greploop-apps"])
            self.assertEqual([e["name"] for e in result.new], ["brand-new"])
            self.assertEqual(result.new[0]["source"], self.SOURCE)
            self.assertEqual(result.skipped, ["unslop (name already in kstack)"])
            self.assertEqual(result.held, ["greploop"])


if __name__ == "__main__":
    unittest.main()
