import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AstraLoopContract(unittest.TestCase):
    def test_skill_is_registered(self):
        manifest = json.loads((ROOT / "kstack.json").read_text())
        entry = next(skill for skill in manifest["skills"] if skill["name"] == "astra-loop")
        self.assertEqual(entry["source"], "karanmrn/kstack")
        self.assertEqual(entry["path"], "skills/astra-loop")

    def test_round_budget_is_explicit(self):
        # This checks the published instruction contract, not model behaviour.
        skill = (ROOT / "skills/astra-loop/SKILL.md").read_text()
        self.assertIn("Default: up to 4 rounds", skill)
        self.assertIn("more only when the user asks", skill)
        self.assertIn("Stop when a round adds no new verified ideas", skill)
