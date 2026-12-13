import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class WorkflowPermissions(unittest.TestCase):
    def test_negative_prompts_and_explicit_action_guard(self):
        prompts = {
            "catch-up": ("Catch me up on this chat", "Read the incident log"),
            "full-stop": ("Do not change anything. Full stop.", "Stop the server"),
            "full-send": ("Explain what full send means", "Prepare a draft only"),
        }
        for skill, examples in prompts.items():
            with self.subTest(skill=skill):
                text = (ROOT / "skills" / skill / "SKILL.md").read_text()
                self.assertIn("explicit workflow request", text)
                self.assertIn("each permitted action", text)
                self.assertIn("zero writes", text)
                for prompt in examples:
                    self.assertIn(prompt, text)

    def test_no_implicit_write_grants(self):
        forbidden = {
            "catch-up": 'A "catch up" request authorizes closing',
            "full-stop": "Disable existing auto-merge and remove the PR",
            "full-send": "The user grants you permission to:",
        }
        for skill, phrase in forbidden.items():
            with self.subTest(skill=skill):
                text = (ROOT / "skills" / skill / "SKILL.md").read_text()
                self.assertNotIn(phrase, text)
