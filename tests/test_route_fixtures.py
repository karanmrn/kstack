"""Offline checks of published route instructions, not model behaviour.

Each fixture gives the same scenario to every skill. These checks establish that
its instructions address the scenario. They cannot prove an agent follows them.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("megacook", "astra-loop", "sol-loop", "council", "swarm", "hill-climb")

# Expected phrases describe the required decision, not a simulated model response.
FIXTURES = {
    "missing tool": "Do not call an unlisted tool.",
    "fixed model unavailable": "Do not substitute a user-requested model.",
    "unknown or forbidden cost": "Do not dispatch when cost is unknown or not authorised.",
    "zero delegation": "Do not dispatch when delegation is prohibited.",
    "provider concurrency limit": "Respect the session and per-provider concurrency limits.",
    "failed or timed-out worker": "A failed or timed-out worker is not a completed result.",
    "failed integration": "Report failed integration and do not claim completion.",
    "requested versus completed": "Report requested, started, and completed workers separately.",
}


class RouteFixtures(unittest.TestCase):
    def test_published_route_contracts(self):
        for skill in SKILLS:
            text = (ROOT / "skills" / skill / "SKILL.md").read_text()
            for scenario, expected in FIXTURES.items():
                with self.subTest(skill=skill, scenario=scenario):
                    self.assertIn(expected, text)

    def test_missing_t3_capability_does_not_trigger_a_direct_call(self):
        for name in ("megacook", "astra-loop", "sol-loop"):
            with self.subTest(skill=name):
                text = (ROOT / "skills" / name / "SKILL.md").read_text()
                self.assertIn("only if it is listed", text)
                self.assertNotIn("try one direct capability call", text)

    def test_megacook_does_not_downgrade_a_hard_task(self):
        text = (ROOT / "skills/megacook/SKILL.md").read_text()
        self.assertIn("Do not silently downgrade the task", text)
        self.assertIn("only when the user did not require the original model", text)

    def test_fixed_panel_is_not_counted_when_a_reviewer_is_missing(self):
        text = (ROOT / "skills/hill-climb/SKILL.md").read_text()
        self.assertIn("only when all four reviewers return usable reviews with scores", text)
        self.assertIn("do not start the panel", text)

    def test_swarm_records_failed_workers_as_gaps(self):
        text = (ROOT / "skills/swarm/SKILL.md").read_text()
        self.assertIn("Do not count it as a completed result", text)
        self.assertNotIn("proceed with N-1", text)
