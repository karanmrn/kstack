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
        link = '[`ci-failure-attribution`](skills/ci-failure-attribution/)'
        for filename, heading, width, family_index in (
            ('README.md', '| Skill | Purpose | Source |', 3, 2),
            ('CATALOG.md', '| Skill | Family | What it does | Source | Licence |', 5, 1),
        ):
            with self.subTest(filename=filename):
                lines = (ROOT / filename).read_text().splitlines()
                start = lines.index(heading) + 2
                rows = []
                for line in lines[start:]:
                    if not line.startswith('|'):
                        break
                    rows.append([cell.strip() for cell in line.strip('|').split('|')])
                matches = [row for row in rows if row[0] == link]
                self.assertEqual(len(matches), 1)
                row = matches[0]
                self.assertEqual(len(row), width)
                self.assertEqual(row[family_index], 'kstack')
                self.assertTrue(row[1 if width == 3 else 2])
                if width == 5:
                    self.assertEqual(row[3:], ['kstack', 'kstack'])
