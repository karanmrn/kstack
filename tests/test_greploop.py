"""Exercise the vendored GitHub wait loop with no network, sleeps or real posts."""
import importlib.util
from pathlib import Path
import unittest

source = Path(__file__).resolve().parents[1]/'skills/greploop/scripts/github_review.py'
spec = importlib.util.spec_from_file_location('review', source)
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


class FakeGitHub(review.GitHub):
    def __init__(self, reactions, checks):
        self.seconds = 0
        self.reactions = reactions
        self.checks = checks

    def command(self, *args):
        if args[-1].endswith('/issues/comments/10'):
            return {'reactions': {'total_count': len(self.reactions)}}
        if args == ('api', '--paginate', '--slurp', 'repos/a/b/issues/comments/10/reactions?per_page=100'):
            return [[{'user': {'login': user}}] for user in self.reactions]
        raise AssertionError(args)

    def head(self, *args):
        return 'abc'

    def snapshot(self, *args):
        return dict(comments=[], reviews=[], checks=self.checks)

    def advance(self, seconds):
        self.seconds += seconds


class Greploop(unittest.TestCase):
    def wait(self, reactions, checks=()):
        client = FakeGitHub(reactions, checks)
        attempt = dict(status='triggered', head='abc', repo='a/b', pr=1, trigger_id=10,
                       triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=list(checks), comments=[], reviews=[])
        review.wait_for_review(client, attempt, 240, 30, lambda: client.seconds, client.advance)

    def test_only_configured_reactions_count(self):
        with self.assertRaises(review.NoResponse):
            self.wait(['teammate', 'different[bot]', None])
        with self.assertRaisesRegex(review.ReviewError, 'review timed out'):
            self.wait(['teammate', 'configured[bot]'])

    def test_ignored_running_check_does_not_confirm_a_new_attempt(self):
        old = dict(name='Greptile', id=3, started_at='2026-01-01T00:00:00Z', head_sha='abc', status='in_progress')
        with self.assertRaises(review.NoResponse):
            self.wait([], [old])
