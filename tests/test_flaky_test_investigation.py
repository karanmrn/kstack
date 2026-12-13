import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FlakyTestInvestigation(unittest.TestCase):
    def test_skill_is_registered(self):
        manifest = json.loads((ROOT / "kstack.json").read_text())
        entry = next(item for item in manifest["skills"] if item["name"] == "flaky-test-investigation")
        self.assertEqual(entry["source"], "karanmrn/kstack")
        self.assertEqual(entry["path"], "skills/flaky-test-investigation")
