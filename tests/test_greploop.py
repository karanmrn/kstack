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
    def wait(self, reactions, checks=(), timeout=240):
        client = FakeGitHub(reactions, checks)
        attempt = dict(status='triggered', head='abc', repo='a/b', pr=1, trigger_id=10,
                       triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=list(checks), comments=[], reviews=[])
        review.wait_for_review(client, attempt, timeout, 30, lambda: client.seconds, client.advance)

    def test_only_configured_reactions_count(self):
        with self.assertRaises(review.NoResponse):
            self.wait(['teammate', 'different[bot]', None])
        with self.assertRaisesRegex(review.ReviewError, 'review timed out'):
            self.wait(['teammate', 'configured[bot]'])

    def test_ignored_running_check_does_not_confirm_a_new_attempt(self):
        old = dict(name='Greptile', id=3, started_at='2026-01-01T00:00:00Z', head_sha='abc', status='in_progress')
        with self.assertRaises(review.NoResponse):
            self.wait([], [old])

    def test_only_current_explicit_account_failures_block(self):
        attempt = dict(head='abc', triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        def evaluate(*checks):
            return review.evaluate(attempt, 'abc', checks, [], [])['status']
        fresh = dict(name='Greptile', id=4, started_at='2026-01-02T00:00:01Z', head_sha='abc', status='completed')
        neutral = dict(fresh, conclusion='neutral')
        success = dict(fresh, id=5, started_at='2026-01-02T00:00:02Z',
                       conclusion='success', output={'summary':'Billing plan active'})
        self.assertEqual(evaluate(success), 'pending')
        self.assertEqual(evaluate(dict(neutral, output={'title':'Billing settings'})), 'pending')
        for text in ('No billing issue detected', 'Billing issue resolved', 'Review the trial expired page'):
            self.assertEqual(evaluate(dict(neutral, output={'summary':text})), 'pending')
        conflict = dict(title='Billing issue', summary='Billing issue resolved. No action needed.')
        self.assertEqual(evaluate(dict(neutral, output=conflict)), 'pending')
        mixed = dict(title='Billing issue', summary='Out of review credits')
        self.assertEqual(evaluate(dict(neutral, output=mixed)), 'blocked')
        repeated = dict(title='Billing issue', summary='Billing issue')
        self.assertEqual(evaluate(dict(neutral, output=repeated)), 'blocked')
        self.assertEqual(evaluate(dict(neutral, output=dict(title='Resolved', summary='Billing issue'))), 'pending')
        for message in ('Out of review credits', 'Billing issue', 'Your trial has expired'):
            blocked = dict(neutral, output={'summary':message})
            self.assertEqual(evaluate(blocked), 'blocked')
            self.assertEqual(evaluate(blocked, success), 'pending')
            self.assertEqual(evaluate(dict(success, output={'summary':message})), 'pending')

    def test_deleted_users_do_not_answer(self):
        attempt = dict(head='abc', triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        snapshot = dict(comments=[{'user':None}], reviews=[{'user':None}], checks=[])
        self.assertFalse(review.answered(attempt, snapshot))
        self.assertEqual(review.evaluate(attempt, 'abc', **snapshot)['status'], 'pending')

    def test_a_replacement_notice_must_persist_for_the_whole_grace_period(self):
        client = FakeGitHub([], [])
        attempt = dict(status='triggered', head='abc', repo='a/b', pr=1, trigger_id=10,
                       triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        def snapshot(*args):
            new = client.seconds >= 60
            check = dict(name='Greptile', id=5 if new else 4, started_at='2026-01-02T00:00:01Z',
                         head_sha='abc', status='completed', conclusion='neutral',
                         output={'title':'Out of credits' if new else 'Billing issue'})
            return dict(comments=[], reviews=[], checks=[check])
        client.snapshot = snapshot
        with self.assertRaisesRegex(review.ReviewError, 'account notice unconfirmed: run a single wait with --timeout 600') as timeout:
            review.wait_for_review(client, attempt, 30, 30, lambda: client.seconds, client.advance)
        self.assertEqual(timeout.exception.status, 'incomplete')
        client.seconds = 0
        with self.assertRaises(review.ReviewBlocked):
            review.wait_for_review(client, attempt, 240, 30, lambda: client.seconds, client.advance)
        self.assertEqual(client.seconds, 120)

    def test_newest_check_controls_overlapping_runs(self):
        attempt = dict(head='abc', triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        old = dict(name='Greptile', id=3, started_at='2026-01-02T00:00:01Z', head_sha='abc', status='in_progress')
        new = dict(old, id=4, started_at='2026-01-02T00:00:02Z', status='completed', conclusion='cancelled')
        with self.assertRaisesRegex(review.ReviewError, 'cancelled'):
            review.evaluate(attempt, 'abc', [new, old], [], [])
        ready = dict(new, conclusion='success')
        self.assertNotEqual(review.evaluate(attempt, 'abc', [ready, old], [], [])['reason'], 'fresh check is still running')
        self.assertEqual(review.evaluate(attempt, 'abc', [old], [], [])['reason'], 'fresh check is still running')

    def test_failed_check_keeps_feedback_and_exposes_the_failure(self):
        attempt = dict(head='abc', triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        failed = dict(name='Greptile', id=4, started_at='2026-01-02T00:00:04Z', head_sha='abc',
                      status='completed', conclusion='failure')
        score = dict(id=5, user={'login':'configured[bot]'}, submitted_at='2026-01-02T00:00:05Z',
                     commit_id='abc', body='Confidence: 2/5')
        waiting = review.evaluate(attempt, 'abc', [failed], [], [])
        self.assertEqual(waiting['status'], 'pending')
        self.assertIn('failed', waiting['reason'])
        skip = dict(id=6, user=score['user'], updated_at=score['submitted_at'], body='Too many files changed')
        direct = dict(attempt, trigger='@greptile')
        self.assertEqual(review.evaluate(direct, 'abc', [failed], [skip], []), waiting)
        with self.assertRaisesRegex(review.ReviewError, 'too many files'):
            review.evaluate(direct, 'abc', [], [skip], [])
        early = dict(skip, updated_at='2026-01-02T00:00:01Z')
        success = dict(failed, conclusion='success')
        with self.assertRaisesRegex(review.ReviewError, 'too many files'):
            review.evaluate(direct, 'abc', [success], [early], [])
        other = dict(skip, body=skip['body'] + '\nLast reviewed commit: https://github.com/a/b/commit/' + 'd'*40)
        stale = dict(skip, updated_at=attempt['triggered_at'])
        self.assertEqual(review.evaluate(direct, 'abc', [success], [other, stale], [])['status'], 'pending')
        self.assertEqual(review.evaluate(direct, 'abc', [success], [early], [score])['status'], 'review_ready')
        alternate = dict(attempt, trigger='@greptile-apps')
        self.assertEqual(review.evaluate(alternate, 'abc', [], [skip], [])['status'], 'pending')
        account = dict(failed, conclusion='neutral', output={'summary':'Out of credits'})
        self.assertEqual(review.evaluate(direct, 'abc', [account], [skip], [])['status'], 'blocked')
        feedback = review.evaluate(attempt, 'abc', [failed], [], [score])
        self.assertEqual(feedback['status'], 'review_ready')
        self.assertEqual(feedback['check_conclusion'], 'failure')
        self.assertEqual(feedback['score'], 2)
        for conclusion in ('cancelled','timed_out','action_required','skipped','stale',None,'unknown'):
            with self.assertRaises(review.ReviewError):
                review.evaluate(attempt, 'abc', [dict(failed, conclusion=conclusion)], [], [score])

    def test_older_scores_do_not_clear_a_newer_check(self):
        attempt = dict(head='abc', triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        old = dict(name='Greptile', id=3, started_at='2026-01-02T00:00:01Z', head_sha='abc', status='in_progress')
        new = dict(old, id=4, started_at='2026-01-02T00:00:04Z', status='completed', conclusion='neutral',
                   output=dict(title='Billing issue',summary='Billing issue resolved. No action needed.'))
        score = dict(id=5, user={'login':'configured[bot]'}, submitted_at='2026-01-02T00:00:02Z',
                     commit_id='abc', body='Confidence: 5/5')
        def status(checks, post):
            return review.evaluate(attempt, 'abc', checks, [], [post])['status']
        self.assertEqual(status([], score), 'review_ready')
        self.assertEqual(status([old, new], score), 'pending')
        later = dict(score, submitted_at='2026-01-02T00:00:05Z')
        self.assertEqual(status([old, new], later), 'review_ready')
        blocked = dict(new, output={'summary':'Out of review credits'})
        self.assertEqual(status([old, blocked], later), 'blocked')
        multiple = dict(new, output=dict(title='Billing issue', summary='Out of review credits'))
        self.assertEqual(status([old, multiple], later), 'blocked')
        successful = dict(new, conclusion='success')
        self.assertEqual(status([successful], score), 'pending')
        self.assertEqual(status([successful], later), 'review_ready')
        same_second = dict(score, submitted_at=successful['started_at'])
        self.assertEqual(status([successful], same_second), 'review_ready')
        at_trigger = dict(score, submitted_at=attempt['triggered_at'])
        self.assertEqual(status([dict(successful, started_at=attempt['triggered_at'])], at_trigger), 'pending')
        ordinary = dict(new, output={'summary':'Review complete'})
        self.assertEqual(status([old, ordinary], later), 'review_ready')
        descriptive = dict(new, output={'title':'Review complete', 'summary':'No billing issue detected'})
        self.assertEqual(status([old, descriptive], later), 'review_ready')

    def test_delayed_reviews_of_another_head_do_not_acknowledge_the_trigger(self):
        attempt = dict(head='abc', triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        item = dict(id=1, user={'login':'configured[bot]'}, submitted_at='2026-01-02T00:00:01Z')
        def answered(commit):
            return review.answered(attempt, dict(checks=[], comments=[], reviews=[dict(item,commit_id=commit)]))
        self.assertFalse(answered('other'))
        self.assertFalse(answered(None))
        self.assertTrue(answered('abc'))

    def test_old_summary_metadata_is_not_a_response(self):
        old = dict(id=6, user={'login':'configured[bot]'}, body='Old summary', updated_at='2026-01-01T00:00:00Z')
        attempt = dict(head='abc', triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[old], reviews=[])
        update = dict(old, updated_at='2026-01-02T00:00:05Z', reactions={'total_count':1})
        def replied(comment):
            return review.answered(attempt, dict(comments=[comment], checks=[], reviews=[]))
        self.assertFalse(replied(update))
        self.assertTrue(replied(dict(update, body='Starting review')))

    def test_head_must_still_match_after_reactions(self):
        client = FakeGitHub([], [])
        attempt = dict(status='triggered', head='abc', repo='a/b', pr=1, trigger_id=10,
                       triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        def reacted(*args):
            client.head = lambda *args: 'def'
            return False
        client.reacted = reacted
        with self.assertRaisesRegex(review.ReviewError, 'head changed'):
            review.wait_for_review(client, attempt, 240, 30, lambda: client.seconds, client.advance)

    def test_editing_a_summary_footer_does_not_refresh_a_score(self):
        head = 'a'*40
        old = dict(id=6, user={'login':'configured[bot]'}, updated_at='2026-01-01T00:00:00Z',
                   body='Confidence: 5/5\nLast reviewed commit: https://github.com/a/b/commit/'+head)
        attempt = dict(head=head, triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[old], reviews=[])
        check = dict(name='Greptile', id=5, started_at='2026-01-02T00:00:01Z', head_sha=head,
                     status='completed', conclusion='success')
        footer = dict(old, updated_at='2026-01-02T00:00:05Z', body=old['body']+'\nEdited footer')
        def status(comment):
            return review.evaluate(attempt, head, [check], [comment], [])['status']
        self.assertEqual(status(footer), 'pending')
        self.assertFalse(review.answered(attempt, dict(checks=[], comments=[footer], reviews=[])))
        self.assertEqual(status(dict(footer, id=7)), 'review_ready')
        self.assertEqual(status(dict(footer, body=old['body'].replace('5/5','3/5'))), 'review_ready')
        attempt['comments'] = [dict(old, body=old['body'].replace(head, 'b'*40))]
        self.assertEqual(status(footer), 'review_ready')

    def test_check_starting_during_reaction_lookup_is_seen_before_silence(self):
        client = FakeGitHub([], [])
        attempt = dict(status='triggered', head='abc', repo='a/b', pr=1, trigger_id=10,
                       triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[], reviews=[])
        def reacted(*args):
            client.checks = [dict(name='Greptile', id=5, started_at='2026-01-02T00:03:00Z',
                                  head_sha='abc', status='in_progress')]
            return False
        client.reacted = reacted
        with self.assertRaises(review.StillReviewing):
            review.wait_for_review(client, attempt, 180, 30, lambda: client.seconds, client.advance)

    def test_old_skip_notice_edits_cannot_redirect_an_attempt(self):
        old = dict(id=6, user={'login':'configured[bot]'}, body='Too many files changed',
                   updated_at='2026-01-01T00:00:00Z')
        attempt = dict(head='abc', triggered_at='2026-01-02T00:00:00Z', bots=['configured[bot]'],
                       checks=[], comments=[old], reviews=[], trigger='@greptile')
        edited = dict(old, updated_at='2026-01-02T00:00:05Z', body=old['body']+'\nEdited footer')
        self.assertEqual(review.evaluate(attempt, 'abc', [], [edited], [])['status'], 'pending')
        self.assertFalse(review.answered(attempt, dict(checks=[], comments=[edited], reviews=[])))
        with self.assertRaisesRegex(review.ReviewError, 'too many files'):
            review.evaluate(attempt, 'abc', [], [dict(edited, id=7)], [])
        attempt['comments'] = [dict(old, body='Review started')]
        with self.assertRaisesRegex(review.ReviewError, 'too many files'):
            review.evaluate(attempt, 'abc', [], [edited], [])

    def test_short_silence_is_incomplete(self):
        with self.assertRaises(review.ReviewError) as early:
            self.wait([], timeout=30)
        self.assertEqual(early.exception.status, 'incomplete')
