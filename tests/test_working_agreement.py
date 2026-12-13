import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/working-agreement/SKILL.md"


class WorkingAgreementContract(unittest.TestCase):
    def test_delivery_evidence_contract(self):
        # This checks the published instruction contract, not model behaviour.
        skill = SKILL.read_text()
        for requirement in (
            "exact commit or URL",
            "command and output",
            "before and after screenshots",
            "phone and desktop",
            "device and viewport",
            "live URL or merged commit",
            "different build",
            "unknown",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, skill)
