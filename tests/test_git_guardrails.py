import json
from pathlib import Path
import subprocess
import unittest

HOOK = Path(__file__).resolve().parents[1] / 'skills/git-guardrails-claude-code/scripts/block-dangerous-git.sh'


class GitGuardrailsTests(unittest.TestCase):
    def run_hook(self, command):
        return subprocess.run(['bash', str(HOOK)], input=json.dumps({'tool_input': {'command': command}}),
                              text=True, capture_output=True).returncode

    def test_blocks_dangerous_git_commands(self):
        for command in ('git -C /tmp push origin main', 'git clean -df',
                        'git restore --source=HEAD file', 'git -c a=b reset --hard',
                        'git branch -D topic', 'git checkout .', 'git restore .',
                        'echo ok && git --git-dir=/tmp/repo push',
                        "bash -c 'git -C /tmp push origin main'",
                        'echo "$(git push)"', "sh -c 'git clean -df'",
                        "sh -c 'git restore --source=HEAD file'",
                        "sh -c 'git reset --hard'", "sh -c 'git branch -D topic'",
                        "sh -c 'git checkout .'", "sh -c 'git restore .'",
                        'git clean --force', 'git clean -fd -- -n'):
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 2)

    def test_allows_read_only_commands(self):
        for command in ('git -C /tmp status', 'git log --oneline', 'git restore --staged file',
                        'git branch -d merged', 'git clean -n', 'git clean --dry-run',
                        'git clean -nfd', 'git clean --force --dry-run',
                        "sh -c 'git clean -nf'"):
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 0)
