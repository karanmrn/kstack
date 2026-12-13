import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/poteto-mode/scripts/worktree-audit.sh'


class WorktreeAuditSafetyTest(unittest.TestCase):
    def test_offline_audit_preserves_private_work_without_external_calls(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / 'repo'
            candidate = root / 'candidate'
            subprocess.run(['git', 'init', '-q', str(repo)], check=True)
            subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit', '--allow-empty', '-qm', 'fixture'], check=True)
            subprocess.run(['git', '-C', str(repo), 'update-ref', 'refs/remotes/origin/main', 'HEAD'], check=True)
            subprocess.run(['git', 'clone', '-q', str(repo), str(candidate)], check=True)
            private = candidate / 'private-draft'
            private.write_text('unique work')
            bindir = root / 'bin'
            bindir.mkdir()
            log = root / 'outbound.log'
            log.write_text('')
            git = bindir / 'git'
            git.write_text('''#!/bin/bash
if [ "$1" = worktree ] && [ "$2" = list ]; then
  printf 'worktree %s\\n\\nworktree %s\\n\\n' "$AUDIT_REPO" "$AUDIT_CANDIDATE"
elif [ "$1" = fetch ]; then
  echo fetch >> "$OUTBOUND_LOG"
  exit 1
elif [ "$1" = worktree ] && [ "$2" = remove ]; then
  echo delete >> "$OUTBOUND_LOG"
  exit 1
else
  exec "$REAL_GIT" "$@"
fi
''')
            git.chmod(0o755)
            for command in ('gh', 'origin', 'curl', 'xcrun', 'openai'):
                stub = bindir / command
                stub.write_text('#!/bin/sh\necho "$(basename "$0")" >> "$OUTBOUND_LOG"\nexit 1\n')
                stub.chmod(0o755)
            rm = bindir / 'rm'
            rm.write_text('''#!/bin/bash
for arg in "$@"; do
  case "$arg" in "$AUDIT_REPO"*|"$AUDIT_CANDIDATE"*) echo delete >> "$OUTBOUND_LOG"; exit 1 ;; esac
done
exec "$REAL_RM" "$@"
''')
            rm.chmod(0o755)
            env = dict(os.environ, PATH=f'{bindir}:' + os.environ['PATH'], AUDIT_REPO=str(repo), AUDIT_CANDIDATE=str(candidate), REAL_GIT=shutil.which('git'), REAL_RM=shutil.which('rm'), OUTBOUND_LOG=str(log), HOME=str(root))
            result = subprocess.run(['bash', str(SCRIPT), '-b', 'origin/main', str(repo)], env=env, text=True, capture_output=True, check=True)
            self.assertEqual(log.read_text(), '')
            self.assertEqual(private.read_text(), 'unique work')
            self.assertIn('hold-state', result.stdout)
            # An explicitly enabled remote lookup must be observable by this fixture.
            subprocess.run(['bash', str(SCRIPT), '--remote', '-b', 'origin/main', str(repo)], env=env, text=True, capture_output=True, check=True)
            self.assertIn('fetch\n', log.read_text())
            self.assertIn('gh\n', log.read_text())

    def test_private_files_are_not_safe(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = root / 'repo'
            candidate = root / 'candidate with spaces'
            subprocess.run(['git', 'init', '-q', str(repo)], check=True)
            subprocess.run(['git', '-C', str(repo), '-c', 'user.name=Test', '-c', 'user.email=test@example.com', 'commit', '--allow-empty', '-qm', 'fixture'], check=True)
            subprocess.run(['git', 'clone', '-q', str(repo), str(candidate)], check=True)
            (candidate / '.git/info/exclude').write_text('private-fixture\n')
            bindir = root / 'bin'
            bindir.mkdir()
            git = shutil.which('git')
            wrapper = bindir / 'git'
            wrapper.write_text('#!/bin/bash\nif [ "$1" = worktree ] && [ "$2" = list ]; then\n  printf "worktree %s\\n\\nworktree %s\\n\\n" "$AUDIT_REPO" "$AUDIT_CANDIDATE"\nelse\n  exec "$REAL_GIT" "$@"\nfi\n')
            wrapper.chmod(0o755)
            for command in ('gh', 'origin'):
                stub = bindir / command
                stub.write_text('#!/bin/sh\nexit 1\n')
                stub.chmod(0o755)
            env = dict(os.environ, PATH=f'{bindir}:' + os.environ['PATH'], AUDIT_REPO=str(repo), AUDIT_CANDIDATE=str(candidate), REAL_GIT=git, HOME=str(root))
            for state in ('clean', 'ignored', 'untracked'):
                if state == 'ignored':
                    (candidate / 'private-fixture').write_text('private data')
                if state == 'untracked':
                    (candidate / 'private-fixture').unlink()
                    (candidate / 'draft').write_text('untracked work')
                result = subprocess.run(['bash', str(SCRIPT), '-b', 'HEAD', str(repo)], env=env, text=True, capture_output=True, check=True)
                rows = [line.split('\t') for line in result.stdout.splitlines() if str(candidate) in line]
                self.assertEqual(len(rows), 1, result.stdout)
                self.assertNotEqual(rows[0][7], 'safe', result.stdout)
                if state != 'clean':
                    self.assertNotEqual(rows[0][3], 'clean', result.stdout)


if __name__ == '__main__':
    unittest.main()
