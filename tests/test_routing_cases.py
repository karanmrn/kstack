import json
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
        self.assertEqual(sum(c['match'] for c in audit), 318)
        labels = Counter((c['skill'], c['match']) for c in audit)
        self.assertTrue(all(count == 2 for count in labels.values()))
        self.assertEqual(len(labels), 318)
        self.assertGreaterEqual(len(holdout), 20)
        self.assertEqual(len({c['prompt'] for c in holdout}), len(holdout))
        self.assertFalse({c['prompt'] for c in audit} & {c['prompt'] for c in holdout})
        self.assertEqual(len({c['id'] for c in audit + holdout}), len(audit + holdout))
        for case in audit + holdout:
            self.assertTrue((ROOT / 'skills' / case['skill'] / 'SKILL.md').is_file())
            self.assertIs(type(case['match']), bool)

    def test_index_covers_pack(self):
        index = (ROOT / 'docs/routing-index.md').read_text()
        for skill in (ROOT / 'skills').iterdir():
            if (skill / 'SKILL.md').is_file():
                self.assertIn(f'| [{skill.name}](../skills/{skill.name}/SKILL.md) |', index, skill.name)


if __name__ == '__main__':
    unittest.main()
