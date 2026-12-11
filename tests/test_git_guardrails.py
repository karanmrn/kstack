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
                        'echo ok && git --git-dir=/tmp/repo push'):
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 2)

    def test_allows_read_only_commands(self):
        for command in ('git -C /tmp status', 'git log --oneline', 'git restore --staged file',
                        'git branch -d merged'):
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 0)
