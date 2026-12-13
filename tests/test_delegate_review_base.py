import os
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "skills/delegate-to-model/scripts/review-commits"


class DelegatedReviewBase(unittest.TestCase):
    def test_committed_review_uses_earlier_commit(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            root = Path(folder)
            repo = root / "repo"
            repo.mkdir()

            def git(*args):
                return subprocess.run(
                    ["git", "-C", str(repo), *args], check=True,
                    capture_output=True, text=True,
                ).stdout.strip()

            git("init", "-q")
            git("config", "user.name", "Test")
            git("config", "user.email", "test@example.invalid")
            (repo / "example.txt").write_text("before\n")
            git("add", "example.txt")
            git("commit", "-qm", "base")
            earlier_commit = git("rev-parse", "HEAD")
            git("branch", "target")
            (repo / "example.txt").write_text("committed change\n")
            git("commit", "-qam", "change for review")
            codex = root / "codex"
            codex.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$CODEX_ARGS"\n')
            codex.chmod(0o755)
            args_file = root / "args"
            env = dict(os.environ, PATH=f"{root}:{os.environ['PATH']}", CODEX_ARGS=str(args_file))

            result = subprocess.run([str(REVIEW), str(repo), "target"], env=env,
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("+committed change", result.stdout)
            self.assertEqual(args_file.read_text().splitlines(),
                             ["exec", "-C", str(repo), "review", "--base", earlier_commit])
            self.assertIn("+committed change", git("diff", earlier_commit, "HEAD"))

            args_file.unlink()
            empty = subprocess.run([str(REVIEW), str(repo), "HEAD"], env=env,
                                   capture_output=True, text=True)
            self.assertNotEqual(empty.returncode, 0)
            self.assertFalse(args_file.exists())


if __name__ == "__main__":
    unittest.main()
