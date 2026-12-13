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

            process = subprocess.Popen([str(REVIEW), str(repo), "target"], env=env,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True)
            prompt = process.stderr.read(len("Review these committed changes? Type yes to continue: "))
            self.assertIn("Type yes", prompt)
            self.assertFalse(args_file.exists())
            stdout, stderr = process.communicate("yes\n")
            result = subprocess.CompletedProcess(process.args, process.returncode, stdout, stderr)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("+committed change", result.stdout)
            self.assertEqual(args_file.read_text().splitlines(),
                             ["exec", "-C", str(repo), "review", "--base", earlier_commit])
            self.assertIn("+committed change", git("diff", earlier_commit, "HEAD"))

            args_file.unlink()
            rejected = subprocess.run([str(REVIEW), str(repo), "target"], env=env,
                                      input="no\n", capture_output=True, text=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertFalse(args_file.exists())

            missing = subprocess.run([str(REVIEW), str(repo), 'missing-baseline'], env=env,
                                     input='yes\n', capture_output=True, text=True)
            self.assertNotEqual(missing.returncode, 0)
            self.assertFalse(args_file.exists())

            process = subprocess.Popen([str(REVIEW), str(repo), "target"], env=env,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.PIPE, text=True)
            process.stderr.read(len("Review these committed changes? Type yes to continue: "))
            (repo / "example.txt").write_text("later change\n")
            git("commit", "-qam", "later change")
            process.communicate("yes\n")
            self.assertNotEqual(process.returncode, 0)
            self.assertFalse(args_file.exists())

            empty = subprocess.run([str(REVIEW), str(repo), "HEAD"], env=env,
                                   capture_output=True, text=True)
            self.assertNotEqual(empty.returncode, 0)
            self.assertFalse(args_file.exists())


if __name__ == "__main__":
    unittest.main()
