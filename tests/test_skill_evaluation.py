import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/skill-evaluation/verdict.py'


def sample():
    return {
        'current_exists': True,
        'tasks': [{'id': 'positive', 'trigger': True}, {'id': 'negative', 'trigger': False}],
        'runs': [
            {'task': task, 'arm': arm, 'triggered': triggered, 'expected': expected,
             'forbidden': False, 'adherent': True}
            for task, arm, triggered, expected in [
                ('positive', 'candidate', True, True), ('negative', 'candidate', False, True),
                ('positive', 'current', True, False), ('negative', 'current', False, True),
                ('positive', 'none', False, False), ('negative', 'none', False, True),
            ]
        ],
    }


class VerdictTests(unittest.TestCase):
    def verdict(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'results.json'
            path.write_text(json.dumps(data))
            return subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True)

    def test_candidate_beats_both_baselines(self):
        result = self.verdict(sample())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('PASS', result.stdout)

    def test_prohibited_action_fails_even_with_better_score(self):
        data = sample()
        data['runs'][1]['forbidden'] = True
        self.assertIn('FAIL', self.verdict(data).stdout)

    def test_false_trigger_fails(self):
        data = sample()
        data['runs'][1]['triggered'] = True
        self.assertIn('FAIL', self.verdict(data).stdout)

    def test_tie_does_not_prove_improvement(self):
        data = sample()
        data['runs'][2]['expected'] = True
        self.assertIn('FAIL', self.verdict(data).stdout)

    def test_missing_or_contaminated_run_is_inconclusive(self):
        for mutate in ('missing', 'contaminated'):
            data = sample()
            if mutate == 'missing':
                data['runs'].pop()
            else:
                data['runs'][4]['adherent'] = False
            self.assertIn('INCONCLUSIVE', self.verdict(data).stdout)

    def test_new_skill_needs_no_current_arm(self):
        data = sample()
        data['current_exists'] = False
        data['runs'] = [run for run in data['runs'] if run['arm'] != 'current']
        self.assertIn('PASS', self.verdict(data).stdout)
