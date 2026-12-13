import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/hill-climb/SKILL.md"
LAUNCH = SKILL.read_text().split("```bash\n", 1)[1].split("```", 1)[0]
STUB = """#!/bin/sh
case "$*" in
    *claude-fable-5-2*|*claude-opus-5-5*)
        case " $* " in
            *' --strict-mcp-config '*) ;;
            *) echo 'Missing --strict-mcp-config' >&2; exit 43 ;;
        esac ;;
esac
case "$*" in
    *claude-opus-5-5*) if [ "$LIMITED" = yes ]; then
        echo 'Allowance exhausted' >&2
        exit 42
    fi ;;
esac
/bin/cat
"""


class ReviewLaunch(unittest.TestCase):
    def launch(self, shell, prompt, limited):
        binary = shutil.which(shell)
        if not binary:
            self.skipTest(f"{shell} unavailable")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        out = root / "round one"
        out.mkdir()
        (out / "prompt.txt").write_bytes(prompt)
        for tool in ("codex", "claude"):
            stub = root / tool
            stub.write_text(STUB)
            stub.chmod(0o700)

        # Restrict PATH after shell startup so only the doubles can run.
        result = subprocess.run(
            [binary, "-f" if shell == "zsh" else "--norc", "-c", 'PATH="$STUBS"\n' + LAUNCH],
            cwd=root, capture_output=True, text=True, timeout=15,
            env={"STUBS": str(root), "REVIEW_OUTPUT_DIR": str(out), "LIMITED": limited},
        )
        return result, out

    def test_long_literal_prompt(self):
        prompt = b"""--diff "it's" $HOME $(pwd) `pwd` *\n""" * 60000
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result, out = self.launch(shell, prompt, "no")
                self.assertEqual(result.returncode, 0, result.stderr)
                for name in ("sol", "astra", "fable", "opus"):
                    self.assertTrue((out / f"{name}.out").read_bytes() == prompt, name)

    def test_missing_tool_stops_before_any_reviewer_starts(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell), tempfile.TemporaryDirectory() as folder:
                binary = shutil.which(shell)
                if not binary:
                    self.skipTest(f"{shell} unavailable")
                root = Path(folder)
                (root / "prompt.txt").write_text("Review")
                codex = root / "codex"
                codex.write_text("#!/bin/sh\n/bin/touch started\n")
                codex.chmod(0o700)
                result = subprocess.run(
                    [binary, "-f" if shell == "zsh" else "--norc", "-c", 'PATH="$STUBS"\n' + LAUNCH],
                    cwd=root, capture_output=True, text=True, timeout=15,
                    env={"STUBS": str(root), "REVIEW_OUTPUT_DIR": str(root)},
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Required tool unavailable: claude", result.stderr)
                self.assertFalse((root / "started").exists())

    def test_exhausted_reviewer(self):
        for shell in ("bash", "zsh"):
            with self.subTest(shell=shell):
                result, out = self.launch(shell, b"Review", "yes")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("opus 42", result.stdout)
                self.assertIn("Allowance exhausted", (out / "opus.err").read_text())
                for name in ("sol", "astra", "fable"):
                    self.assertIn(f"{name} 0", result.stdout)
                    self.assertEqual((out / f"{name}.out").read_bytes(), b"Review")
