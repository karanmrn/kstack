import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class FlakyTestInvestigation(unittest.TestCase):
    def test_skill_is_registered_and_contains_investigation_guardrails(self):
        manifest = json.loads((ROOT / "kstack.json").read_text())
        entry = next(item for item in manifest["skills"] if item["name"] == "flaky-test-investigation")
        self.assertEqual(entry["source"], "karanmrn/kstack")
        self.assertEqual(entry["path"], "skills/flaky-test-investigation")
        skill = (ROOT / entry["path"] / "SKILL.md").read_text().lower()
        for phrase in ("failure signature", "sample count", "environment", "alone",
                       "normal concurrency", "baseline", "original threshold",
                       "contention", "shared state", "cleanup", "retry until green"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, skill)
