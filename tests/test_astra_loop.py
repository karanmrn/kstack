import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AstraLoopContract(unittest.TestCase):
    def test_skill_is_registered_and_its_safety_contract_is_present(self):
        manifest = json.loads((ROOT / "kstack.json").read_text())
        entry = next(skill for skill in manifest["skills"] if skill["name"] == "astra-loop")
        self.assertEqual(entry["source"], "karanmrn/kstack")
        self.assertEqual(entry["path"], "skills/astra-loop")
        skill = (ROOT / entry["path"] / "SKILL.md").read_text()
        for requirement in (
            '"astra loop"', "orchestrator_capabilities", "delegate_task",
            'mode: "async"', "Do not substitute", "one Astra worker",
            "performance", "reliability", "security", "wild ideas",
            "proposed", "verified", "rejected", "built", "measured",
            "user picks", "before and after", "2 rounds", "4 rounds",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, skill)
