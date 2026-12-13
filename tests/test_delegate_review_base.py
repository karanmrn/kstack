import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path


SKILL = Path(__file__).resolve().parents[1] / "skills/delegate-to-model/SKILL.md"


class DelegatedReviewBase(unittest.TestCase):
    def test_committed_changes_are_in_review(self):
        text = SKILL.read_text()
        setup = text.split("```bash\n", 1)[1].split("```", 1)[0]
        review = re.search(r'--base "\$[a-z_]+"', text)
        self.assertIsNotNone(review, "The skill must provide a committed review command")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            repo = root / "repo"
            repo.mkdir()
            def git(*args):
                return subprocess.run(["git", "-C", str(repo), *args], check=True,
                                      capture_output=True, text=True).stdout.strip()
            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.invalid")
            (repo / "example.txt").write_text("before\n")
            git("add", "example.txt")
            git("commit", "-qm", "base")
            review_base = git("rev-parse", "HEAD")
            (repo / "example.txt").write_text("committed change\n")
            git("commit", "-qam", "change for review")
            stub = root / "codex"
            stub.write_text('#!/bin/sh\nexec git -C "$3" diff "$6" HEAD\n')
            stub.chmod(0o755)
            env = dict(os.environ, repo=str(repo), before=str(root / "before"),
                       review_base=review_base, PATH=f"{root}:{os.environ['PATH']}")
            result = subprocess.run(["bash", "-c", setup + "\ncodex exec -C \"$repo\" review " + review.group()],
                                    env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("+committed change", result.stdout)


if __name__ == "__main__":
    unittest.main()
