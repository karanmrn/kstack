import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class CiFailureAttributionSkill(unittest.TestCase):
    def test_registered_and_rendered(self):
        manifest = json.loads((ROOT / 'kstack.json').read_text())
        entry = next(s for s in manifest['skills'] if s['name'] == 'ci-failure-attribution')
        self.assertEqual(entry['source'], 'karanmrn/kstack')
        self.assertEqual(entry['path'], 'skills/ci-failure-attribution')
        for filename in ('README.md', 'CATALOG.md'):
            self.assertIn('ci-failure-attribution', (ROOT / filename).read_text())

    def test_attribution_requires_comparable_base_evidence(self):
        skill = (ROOT / 'skills/ci-failure-attribution/SKILL.md').read_text()
        for phrase in ('Never call a failure pre-existing without running the base',
                       'same failure signature', 'unknown', 'runner', 'dependencies',
                       'babysit-pr', 'diagnosing-bugs', 'required check'):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, skill)
