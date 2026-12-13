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
