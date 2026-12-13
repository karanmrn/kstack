import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/delivery-verification/SKILL.md"


class EvidenceCapture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")
        (self.root / "CATALOG.md").write_text("original\n")
        self.git("add", "CATALOG.md")
        self.git("commit", "-qm", "initial")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, check=True,
                              text=True, capture_output=True).stdout.strip()

    def capture(self):
        text = SKILL.read_text()
        command = text.split("```sh\n", 1)[1].split("```", 1)[0]
        return subprocess.run(["sh", "-c", command], cwd=self.root, check=True,
                              text=True, capture_output=True).stdout

    def test_clean_capture_identifies_exact_commit(self):
        self.assertIn(self.git("rev-parse", "HEAD"), self.capture())
        self.assertNotIn("CATALOG.md", self.capture())

    def test_generated_change_and_untracked_file_are_visible(self):
        (self.root / "CATALOG.md").write_text("changed\n")
        (self.root / "proof.txt").write_text("untracked\n")
        result = self.capture()
        self.assertIn("CATALOG.md", result)
        self.assertIn("proof.txt", result)

    def test_new_commit_changes_the_recorded_revision(self):
        before = self.capture()
        (self.root / "CATALOG.md").write_text("changed\n")
        self.git("add", "CATALOG.md")
        self.git("commit", "-qm", "update")
        after = self.capture()
        self.assertNotEqual(before, after)
        self.assertIn(self.git("rev-parse", "HEAD"), after)
