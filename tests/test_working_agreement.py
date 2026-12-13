import unittest
from pathlib import Path


class SkillEvaluationGuidance(unittest.TestCase):
    def test_skill_changes_have_comparable_baselines_and_results(self):
        skill = (Path(__file__).resolve().parents[1] / "skills/working-agreement/SKILL.md").read_text()
        section = skill.split("## Evaluate skill changes\n", 1)[1].split("\n## ", 1)[0]
        for requirement in (
            "same tasks", "candidate", "current skill", "no-skill baseline",
            "positive and negative trigger prompts", "observable pass criteria",
            "regressions", "uncertainty", "hill-climb",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, section)


if __name__ == "__main__":
    unittest.main()
