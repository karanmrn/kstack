import json
import re
from collections import Counter
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'score-routing.py'


class RoutingCasesTest(unittest.TestCase):
    def test_scoring_rejects_incomplete_or_duplicate_predictions(self):
        cases = [{'id': 'one', 'skill': 'a', 'match': True},
                 {'id': 'two', 'skill': 'a', 'match': False}]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'cases.json').write_text(json.dumps(cases))
            (root / 'answers.json').write_text(json.dumps([
                {'id': 'one', 'selected': True}, {'id': 'two', 'selected': True}]))
            def run():
                return subprocess.run([sys.executable, str(SCRIPT), str(root / 'cases.json'),
                                       str(root / 'answers.json')], capture_output=True, text=True)
            result = run()
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertIn('false positives: 1', result.stdout)
            (root / 'answers.json').write_text(json.dumps([{'id': 'one', 'selected': True}]))
            self.assertEqual(run().returncode, 2)
            (root / 'answers.json').write_text(json.dumps([
                {'id': 'one', 'selected': True}, {'id': 'one', 'selected': False}]))
            self.assertEqual(run().returncode, 2)
            (root / 'answers.json').write_text(json.dumps([
                {'id': 'one', 'selected': True}, {'id': 'two', 'selected': False}]))
            self.assertEqual(run().returncode, 0)

    def test_audit_and_holdout_fixtures(self):
        audit = json.loads((ROOT / 'tests/fixtures/routing/audit.json').read_text())
        holdout = json.loads((ROOT / 'tests/fixtures/routing/holdout.json').read_text())
        audit_labels = json.loads((ROOT / 'tests/fixtures/routing/audit-labels.json').read_text())
        holdout_labels = json.loads((ROOT / 'tests/fixtures/routing/holdout-labels.json').read_text())
        self.assertEqual(len(audit), 636)
        self.assertEqual(len({c['skill'] for c in audit}), 159)
        self.assertEqual(sum(c['match'] for c in audit_labels), 318)
        labels_by_id = {c['id']: c['match'] for c in audit_labels}
        labels = Counter((c['skill'], labels_by_id[c['id']]) for c in audit)
        self.assertEqual(len(labels), 318)
        self.assertTrue(all(count == 2 for count in labels.values()))
        tdd = next(c for c in audit if c['skill'] == 'tdd' and c['prompt'] == 'Develop a new feature with TDD')
        self.assertFalse(labels_by_id[tdd['id']])
        alternate = json.loads((ROOT / 'tests/fixtures/routing/audit-alternate-labels.json').read_text())
        self.assertEqual(alternate, [{'id': tdd['id'], 'match': True}])
        self.assertGreaterEqual(len(holdout), 20)
        self.assertEqual(len({c['prompt'] for c in holdout}), len(holdout))
        self.assertFalse({c['prompt'] for c in audit} & {c['prompt'] for c in holdout})
        self.assertEqual(len({c['id'] for c in audit + holdout}), len(audit + holdout))
        for cases, expected in ((audit, audit_labels), (holdout, holdout_labels)):
            self.assertEqual({c['id'] for c in cases}, {c['id'] for c in expected})
            self.assertEqual(len(cases), len(expected))
            self.assertTrue(all(set(c) == {'id', 'skill', 'prompt'} for c in cases))
            self.assertTrue(all(type(c['match']) is bool for c in expected))

    def test_decide_cases_have_separate_answers_for_each_profile_skill(self):
        folder = ROOT / 'tests/fixtures/decide'
        cases = json.loads((folder / 'cases.json').read_text())
        labels = json.loads((folder / 'labels.json').read_text())
        skills = json.loads((ROOT / 'kstack.json').read_text())['profiles']['decide']
        answers = {row['id']: row['match'] for row in labels}
        self.assertEqual(len(answers), len(labels))
        self.assertCountEqual([row['id'] for row in cases], answers.keys())
        for row in cases:
            self.assertEqual(set(row), {'id', 'skill', 'prompt'})
            self.assertTrue(row['prompt'].strip())
            self.assertIs(type(answers[row['id']]), bool)
        self.assertEqual({(row['skill'], answers[row['id']]) for row in cases},
                         {(skill, answer) for skill in skills for answer in (True, False)})

    def test_render_updates_routing_index_for_pack_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'docs').mkdir()
            (root / 'skills' / 'alpha').mkdir(parents=True)
            (root / 'skills' / 'alpha' / 'SKILL.md').write_text(
                '---\nname: alpha\ndescription: Inspect the alpha system.\n---\n')
            (root / 'skills' / 'beta').mkdir()
            (root / 'skills' / 'beta' / 'SKILL.md').write_text(
                '---\nname: beta\ndescription: Inspect the beta system.\n---\n')
            (root / 'README.md').write_text('<!-- kstack:skills:start -->\n<!-- kstack:skills:end -->\n')
            (root / 'docs' / 'routing-index.md').write_text(
                '<!-- core-skills:start -->\n'
                '| [beta](../skills/beta/SKILL.md) | Inspect beta. | [alpha](../skills/alpha/SKILL.md) |\n'
                '<!-- core-skills:end -->\n'
                '<!-- optional-skills:start -->\n<!-- optional-skills:end -->\n'
                'Compare [alpha](../skills/alpha/SKILL.md).\n')
            manifest = {'repository': 'owner/repo',
                        'families': [{'name': 'Test', 'sources': ['owner/repo']}],
                        'skills': [{'name': 'alpha', 'source': 'owner/repo', 'path': 'alpha'},
                                   {'name': 'beta', 'source': 'owner/repo', 'path': 'beta'},
                                   {'name': 'remote', 'source': 'owner/repo', 'path': 'remote',
                                    'commit': 'abc', 'summary': 'Review remote work.'}],
                        'optional': [{'name': 'icons', 'family': 'design', 'source': 'owner/repo',
                                      'path': 'icons', 'commit': 'abc', 'license': 'MIT', 'additional_families': ['workflows'],
                                      'summary': 'Audit an icon set.'}]}
            def render():
                (root / 'kstack.json').write_text(json.dumps(manifest))
                subprocess.run([sys.executable, str(ROOT / 'scripts/kstack.py'), '--root', str(root),
                                'render'], check=True, capture_output=True, text=True)
                return (root / 'docs' / 'routing-index.md').read_text()
            index = render()
            self.assertIn('| [alpha](../skills/alpha/SKILL.md) | Inspect the alpha system. |', index)
            self.assertIn('| Review remote work. |', index)
            self.assertIn('| design, workflows | Installable | Audit an icon set. |', index)
            alpha = manifest['skills'].pop(0)
            index = render()
            self.assertNotIn('[alpha](', index)
            self.assertIn('Compare <!-- kstack-ref:alpha -->alpha<!-- /kstack-ref -->.', index)
            self.assertIn('[remote]', index)
            manifest['skills'].append(alpha)
            index = render()
            self.assertIn('| [beta](../skills/beta/SKILL.md) | Inspect beta. | [alpha](../skills/alpha/SKILL.md) |', index)
            self.assertIn('Compare [alpha](../skills/alpha/SKILL.md).', index)
            (root / 'skills' / 'alpha' / 'SKILL.md').unlink()
            alpha.update(commit='abc', summary='Inspect alpha.')
            index = render()
            self.assertNotIn('[alpha](../skills/alpha/SKILL.md)', index)
            (root / 'skills' / 'alpha' / 'SKILL.md').write_text(
                '---\nname: alpha\ndescription: Inspect the alpha system.\n---\n')
            index = render()
            self.assertIn('| [beta](../skills/beta/SKILL.md) | Inspect beta. | [alpha](../skills/alpha/SKILL.md) |', index)
            self.assertIn('Compare [alpha](../skills/alpha/SKILL.md).', index)

    def test_index_covers_pack(self):
        manifest = json.loads((ROOT / 'kstack.json').read_text())
        index = (ROOT / 'docs/routing-index.md').read_text()
        index = re.sub(r'<!--.*?-->', '', index, flags=re.S)
        index = re.sub(r'```.*?```', '', index, flags=re.S)
        rows = [line.split('|') for line in index.splitlines() if line.lstrip().startswith('|')]
        links = {}
        for row in rows:
            if len(row) < 4:
                continue
            match = re.fullmatch(r'\s*\[([^]]+)\]\(([^)]+)\)\s*', row[1])
            if match:
                links.setdefault(match.group(1), set()).add((match.group(2), row[2].strip(), row[3].strip()))
        for skill in manifest['skills']:
            if (ROOT / 'skills' / skill['name'] / 'SKILL.md').is_file():
                url = f"../skills/{skill['name']}/SKILL.md"
            else:
                url = f"https://github.com/{skill['source']}/tree/{skill['commit']}/{skill['path']}"
            self.assertIn(url, {entry[0] for entry in links[skill['name']]})
        for skill in manifest['optional']:
            url = f"https://github.com/{skill['source']}/tree/{skill['commit']}/{skill['path']}"
            families = {skill['family'], *skill.get('additional_families', [])}
            self.assertTrue(any(
                entry[0] == url and {family.strip() for family in entry[1].split(',')} == families
                for entry in links[skill['name']]
            ), skill['name'])



if __name__ == '__main__':
    unittest.main()
