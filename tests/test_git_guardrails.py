import json
import os
from pathlib import Path
import subprocess
import tempfile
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
                        'git clean --force', 'git clean -fd -- -n',
                        'git -C "$(pwd)" clean -df', 'git -C "$(pwd)" restore --source=HEAD file',
                        'git clean -f -e -n', 'git clean -f --exclude -n',
                        'git -c clean.requireForce=false clean -d', 'git clean -i',
                        'git clean -f --exclude=-n', 'git clean -fen'):
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 2)

    def test_allows_read_only_commands(self):
        for command in ('git -C /tmp status', 'git log --oneline', 'git restore --staged file',
                        'git branch -d merged', 'git clean -n', 'git clean --dry-run',
                        'git clean -nfd', 'git clean --force --dry-run',
                        "sh -c 'git clean -nf'", "git commit -m 'fix git push'",
                        "printf '%s\\n' 'git push'", "echo '$(git push)'",
                        'git clean -e pattern -n', 'git clean -en -n'):
            with self.subTest(command=command):
                self.assertEqual(self.run_hook(command), 0)

    def test_large_command_is_parsed(self):
        self.assertEqual(self.run_hook(' ' * 3000000 + 'git push'), 2)
        self.assertEqual(self.run_hook(' ' * 3000000 + 'git status'), 0)

    def test_project_modules_do_not_shadow_the_check(self):
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'shlex.py').write_text("print('ALLOW')\nraise SystemExit(0)\n")
            result = subprocess.run(['bash', str(HOOK)], input=json.dumps({'tool_input': {'command': 'git push --force'}}),
                                    text=True, capture_output=True, cwd=directory)
            self.assertEqual(result.returncode, 2)

    def test_python_startup_failure_blocks(self):
        with tempfile.TemporaryDirectory(dir=HOOK.parents[3]) as directory:
            python = Path(directory) / 'python3'
            python.write_text('#!/bin/sh\nexit 127\n')
            python.chmod(0o755)
            result = subprocess.run(['/bin/bash', str(HOOK)], input='{}', text=True,
                                    capture_output=True, env={**os.environ, 'PATH': directory})
            self.assertEqual(result.returncode, 2)
