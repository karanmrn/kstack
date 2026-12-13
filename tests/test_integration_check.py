import os
from pathlib import Path
import subprocess
import tempfile
import unittest

CHECK = Path(__file__).resolve().parents[1] / 'scripts' / 'check-integration.py'


class IntegrationCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / 'repo'
        self.repo.mkdir()
        self.git('init', '-b', 'master')
        self.git('config', 'user.name', 'Fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        (self.repo / 'scripts').mkdir()
        (self.repo / 'scripts/kstack.py').write_text("from pathlib import Path\na = Path('a').read_text()\nb = Path('b').read_text()\nPath('generated').write_text('bad' if a == b == 'on' else 'ok')\n")
        (self.repo / 'scripts/test-all.sh').write_text("#!/bin/sh\n[ \"$(cat generated)\" = ok ]\n")
        for name, content in [('a', 'off'), ('b', 'off'), ('generated', 'ok')]:
            (self.repo / name).write_text(content)
        self.git('add', '.')
        self.git('commit', '-m', 'base')
        for branch, file in [('one', 'a'), ('two', 'b')]:
            self.git('checkout', '-b', branch, 'master')
            (self.repo / file).write_text('on')
            self.git('add', file)
            self.git('commit', '-m', branch)
        self.git('checkout', 'master')

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.repo, check=True, capture_output=True, text=True)

    def check(self, *refs):
        return subprocess.run(['python3', str(CHECK), *refs], cwd=self.repo,
                              capture_output=True, text=True, env={**os.environ, 'GIT_CONFIG_NOSYSTEM': '1'})

    def test_individual_branches_pass_but_combined_stale_output_fails(self):
        for branch in ('one', 'two'):
            result = self.check(branch)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('Combined commit:', result.stdout)
        combined = self.check('one', 'two')
        self.assertNotEqual(combined.returncode, 0, combined.stdout)
        self.assertIn('generated', combined.stdout + combined.stderr)
        self.assertIn('freshness=failed tests=0', combined.stdout)
        self.assertEqual(self.git('status', '--porcelain').stdout, '')

    def test_stale_generated_file_is_not_repaired_before_tests(self):
        self.git('checkout', '-b', 'stale', 'master')
        (self.repo / 'generated').write_text('bad')
        self.git('add', 'generated')
        self.git('commit', '-m', 'stale generated file')
        self.git('checkout', 'master')
        result = self.check('stale')
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('freshness=failed tests=1', result.stdout)

    def test_conflict_reports_the_file(self):
        self.git('checkout', '-b', 'conflict', 'master')
        (self.repo / 'a').write_text('different')
        self.git('add', 'a')
        self.git('commit', '-m', 'conflicting change')
        self.git('checkout', 'master')
        result = self.check('one', 'conflict')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Conflicts:', result.stdout)
        self.assertIn('a', result.stdout)

    def test_test_runner_failure_is_reported(self):
        self.git('checkout', '-b', 'failing-test', 'master')
        (self.repo / 'scripts/test-all.sh').write_text('#!/bin/sh\nexit 7\n')
        self.git('add', 'scripts/test-all.sh')
        self.git('commit', '-m', 'fail runner')
        self.git('checkout', 'master')
        result = self.check('failing-test')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('tests=7', result.stdout)

    def test_pull_request_number_fetches_head_from_origin(self):
        self.git('update-ref', 'refs/pull/17/head', 'one')
        expected_head = self.git('rev-parse', 'one').stdout.strip()
        self.git('remote', 'add', 'origin', str(self.repo))
        result = self.check('17')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f'Input 17: {expected_head}\n', result.stdout)

    def test_missing_ref_fails(self):
        result = self.check('missing-branch')
        self.assertNotEqual(result.returncode, 0)


if __name__ == '__main__':
    unittest.main()
