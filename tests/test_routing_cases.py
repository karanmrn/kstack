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
        self.assertEqual(len(audit), 636)
        self.assertEqual(len({c['skill'] for c in audit}), 159)
        self.assertEqual(sum(c['match'] for c in audit), 319)
        labels = Counter((c['skill'], c['match']) for c in audit)
        self.assertEqual(labels[('tdd', True)], 3)
        self.assertEqual(labels[('tdd', False)], 1)
        self.assertTrue(all(count == 2 for key, count in labels.items() if key[0] != 'tdd'))
        self.assertEqual(len(labels), 318)
        self.assertGreaterEqual(len(holdout), 20)
        self.assertEqual(len({c['prompt'] for c in holdout}), len(holdout))
        self.assertFalse({c['prompt'] for c in audit} & {c['prompt'] for c in holdout})
        self.assertEqual(len({c['id'] for c in audit + holdout}), len(audit + holdout))
        for case in audit + holdout:
            self.assertTrue((ROOT / 'skills' / case['skill'] / 'SKILL.md').is_file())
            self.assertIs(type(case['match']), bool)

    def test_render_updates_routing_index_for_pack_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'docs').mkdir()
            (root / 'skills' / 'alpha').mkdir(parents=True)
            (root / 'skills' / 'alpha' / 'SKILL.md').write_text(
                '---\nname: alpha\ndescription: Inspect the alpha system.\n---\n')
            (root / 'README.md').write_text('<!-- kstack:skills:start -->\n<!-- kstack:skills:end -->\n')
            (root / 'docs' / 'routing-index.md').write_text(
                '<!-- core-skills:start -->\n<!-- core-skills:end -->\n'
                '<!-- optional-skills:start -->\n<!-- optional-skills:end -->\n')
            manifest = {'repository': 'owner/repo',
                        'families': [{'name': 'Test', 'sources': ['owner/repo']}],
                        'skills': [{'name': 'alpha', 'source': 'owner/repo', 'path': 'alpha'},
                                   {'name': 'remote', 'source': 'owner/repo', 'path': 'remote',
                                    'commit': 'abc', 'summary': 'Review remote work.'}],
                        'optional': [{'name': 'icons', 'family': 'design', 'source': 'owner/repo',
                                      'path': 'icons', 'commit': 'abc', 'license': 'MIT',
                                      'summary': 'Audit an icon set.'}]}
            def render():
                (root / 'kstack.json').write_text(json.dumps(manifest))
                subprocess.run([sys.executable, str(ROOT / 'scripts/kstack.py'), '--root', str(root),
                                'render'], check=True, capture_output=True, text=True)
                return (root / 'docs' / 'routing-index.md').read_text()
            index = render()
            self.assertIn('| [alpha](../skills/alpha/SKILL.md) | Inspect the alpha system. |', index)
            self.assertIn('| Review remote work. |', index)
            self.assertIn('| design | Installable | Audit an icon set. |', index)
            manifest['skills'] = [manifest['skills'][1]]
            index = render()
            self.assertNotIn('[alpha]', index)
            self.assertIn('[remote]', index)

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
