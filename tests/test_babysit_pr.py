"""Offline regression tests for the pull request watcher."""
import contextlib
import io
import json
import runpy
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'skills/babysit-pr/scripts/pr-wait'
MODULE = runpy.run_path(str(SCRIPT))
Watcher = MODULE['Watcher']
HEAD = 'a' * 40


def thread(resolved=False):
    return {'isResolved': resolved, 'path': 'sample', 'line': 2,
            'comments': {'nodes': [{'author': {'login': 'reviewer'}, 'id': '1',
                                    'body': 'pending', 'url': 'fixture'}]}}


def pr(threads=(), reviews=(), comments=()):
    return {'state': 'OPEN', 'baseRefName': 'master', 'headRefOid': HEAD,
            'viewer': 'me', 'author': {'login': 'author'},
            'comments': {'nodes': list(comments)}, 'reviews': {'nodes': list(reviews)},
            'reviewThreads': {'nodes': list(threads)}, 'mergeStateStatus': 'CLEAN'}


class WatcherTest(unittest.TestCase):
    def watcher(self, data, bot='skipping'):
        with patch.object(Watcher, 'load', return_value=None):
            w = Watcher('fixture/project', 1, 'ready', 20)
        w.required = {'unit'}
        w.fetch_pr = lambda: data
        w.fetch_head = lambda: HEAD
        w.fetch_checks = lambda: {'unit': {'bucket': 'pass'}, **(
            {'Greptile': {'bucket': bot}} if bot else {})}
        w.save = lambda: None
        return w

    def outcome(self, w):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                w.poll()
                w.poll()
            except SystemExit as exc:
                return exc.code, out.getvalue()
        return None, out.getvalue()

    def test_skipped_or_neutral_check_without_review_is_not_ready(self):
        for bucket in ('skipping', 'neutral'):
            with self.subTest(bucket=bucket):
                code, output = self.outcome(self.watcher(pr(), bucket))
                self.assertEqual(code, 1 if bucket == 'neutral' else None, output)
                self.assertNotIn('ready on', output)

    def test_adverse_reviews_do_not_count_and_are_reported(self):
        for state in ('DISMISSED', 'CHANGES_REQUESTED'):
            review = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                      'commit': {'oid': HEAD}, 'id': 'r', 'body': '', 'state': state, 'url': 'adverse-url'}
            code, output = self.outcome(self.watcher(pr(reviews=[review]), 'pass'))
            self.assertNotEqual(code, 0, output)
            self.assertIn(state.lower().replace('_', ' '), output)
            self.assertIn('adverse-url', output)

    def test_adverse_review_is_not_hidden_by_matching_summary(self):
        author = {'login': 'greptile[bot]', '__typename': 'Bot'}
        review = {'author': author, 'commit': {'oid': HEAD}, 'id': 'r',
                  'body': '', 'state': 'CHANGES_REQUESTED', 'url': 'adverse-url'}
        summary = {'author': author, 'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        code, output = self.outcome(self.watcher(pr(reviews=[review], comments=[summary]), 'pass'))
        self.assertNotEqual(code, 0, output)
        self.assertIn('adverse-url', output)

    def test_required_skip_needs_explicit_allowance(self):
        comment = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        for until in ('green', 'ready'):
            for allow in (False, True):
                with self.subTest(until=until, allow=allow):
                    w = self.watcher(pr(comments=[comment]), None)
                    w.until = until
                    w.allow_skipped = allow
                    w.fetch_checks = lambda: {'unit': {'bucket': 'skipping'}}
                    code, output = self.outcome(w)
                    self.assertEqual(code, 0 if allow else 1, output)
                    self.assertIn('1 skipped' if allow else 'required check skipped', output)
                    self.assertNotIn('1/1 green', output)

    def test_allow_skipped_flag_reaches_watcher(self):
        calls = []
        class FakeWatcher:
            def __init__(self, *args):
                calls.append(args)
            def run(self):
                pass
        main = MODULE['main']
        with patch('sys.argv', ['pr-wait', '1', '--allow-skipped']):
            with patch.dict(main.__globals__, {'Watcher': FakeWatcher,
                            'parse_target': lambda *args: ('fixture/project', 1),
                            'lock': lambda *args: None}):
                main()
        self.assertIs(calls[0][-1], True)

    def test_old_current_trusted_change_request_blocks_fresh_summary(self):
        author = {'login': 'greptile[bot]', '__typename': 'Bot'}
        review = {'author': author, 'commit': {'oid': HEAD}, 'id': 'r',
                  'body': '', 'state': 'CHANGES_REQUESTED', 'url': 'change-request',
                  'submittedAt': '2026-01-01T11:00:00Z'}
        summary = {'author': author, 'id': 's', 'body': 'Reviewed revision ' + HEAD,
                   'url': 'summary', 'updatedAt': '2026-01-01T12:00:01Z'}
        w = self.watcher_with_rerun(pr(reviews=[review], comments=[summary]), 'greptile')
        code, output = self.outcome(w)
        self.assertEqual(code, 1, output)
        self.assertIn('change-request', output)

    def test_advisory_change_request_reports_but_does_not_stop_waiting_or_ready(self):
        review = {'author': {'login': 'coderabbitai[bot]', '__typename': 'Bot'},
                  'commit': {'oid': HEAD}, 'id': 'c', 'body': '',
                  'state': 'CHANGES_REQUESTED', 'url': 'advisory-url'}
        summary = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        for comments, expected in (([], None), ([summary], 0)):
            with self.subTest(expected=expected):
                w = self.watcher(pr(reviews=[review], comments=comments), 'pass')
                w.baseline = False
                code, output = self.outcome(w)
                self.assertEqual(code, expected, output)
                self.assertIn('advisory-url', output)

    def test_advisory_failure_is_reported_but_required_failure_blocks(self):
        summary = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        for required, expected in (({'unit'}, 0), ({'unit', 'CodeRabbit'}, 1)):
            w = self.watcher(pr(comments=[summary]), None)
            w.required = required
            w.fetch_checks = lambda: {'unit': {'bucket': 'pass'},
                                      'CodeRabbit': {'bucket': 'fail', 'link': 'bot-check',
                                                     'description': 'failed'}}
            code, output = self.outcome(w)
            self.assertEqual(code, expected, output)
            self.assertIn('CodeRabbit' if expected else 'coderabbit failed', output)

    def test_approval_supersedes_trusted_change_request(self):
        author = {'login': 'greptile[bot]', '__typename': 'Bot'}
        reviews = [{'author': author, 'commit': {'oid': HEAD}, 'id': state,
                    'body': '', 'state': state, 'url': state}
                   for state in ('CHANGES_REQUESTED', 'APPROVED')]
        code, output = self.outcome(self.watcher(pr(reviews=reviews), 'pass'))
        self.assertEqual(code, 0, output)
        self.assertIn('ready on', output)

    def test_unknown_check_bucket_is_rejected_even_with_current_summary(self):
        comment = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        w = self.watcher(pr(comments=[comment]), None)
        w.fetch_checks = lambda: {'unit': {'bucket': 'neutral'}}
        code, output = self.outcome(w)
        self.assertEqual(code, 1, output)
        self.assertIn('unrecognised', output)

    def test_unknown_duplicate_check_is_rejected_before_collapsing(self):
        w = self.watcher(pr())
        for rows in ([{'name': 'unit', 'bucket': 'neutral'}, {'name': 'unit', 'bucket': 'pass'}],
                     [{'name': 'unit', 'bucket': 'pass'}, {'name': 'unit', 'bucket': 'neutral'}]):
            response = subprocess.CompletedProcess([], 0, json.dumps(rows), '')
            with patch.dict(Watcher.fetch_checks.__globals__, {'gh': lambda *args, **kwargs: response}):
                with self.assertRaisesRegex(MODULE['GhError'], 'unrecognised check state'):
                    Watcher.fetch_checks(w)

    def test_changes_requested_blocks_other_bots_current_review(self):
        author = {'login': 'greptile[bot]', '__typename': 'Bot'}
        review = {'author': author, 'commit': {'oid': HEAD}, 'id': 'r',
                  'body': '', 'state': 'CHANGES_REQUESTED', 'url': 'adverse-url'}
        summary = {'author': {'login': 'macroscope[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        code, output = self.outcome(self.watcher(pr(reviews=[review], comments=[summary]), 'pass'))
        self.assertEqual(code, 1, output)
        self.assertIn('adverse-url', output)

    def test_no_ci_discovery_is_bounded_and_bot_checks_do_not_count(self):
        for required in (set(), {'unit'}):
            for checks in ({}, {'Greptile': {'bucket': 'pass'}}):
                with self.subTest(required=required, checks=checks):
                    w = self.watcher(pr(), None)
                    w.required = required
                    w.fetch_checks = lambda: checks
                    with patch.dict(Watcher.poll.__globals__, {'monotonic': lambda: 1000}):
                        w.discovery_head = HEAD
                        w.discovery_started = 900
                        code, output = self.outcome(w)
                    self.assertEqual(code, 1, output)
                    self.assertIn('no CI observed', output)

    def test_no_ci_discovery_waits_and_restarts_for_new_head(self):
        data = pr()
        w = self.watcher(data, None)
        w.required = set()
        w.fetch_checks = lambda: {}
        with patch.dict(Watcher.poll.__globals__, {'monotonic': lambda: 1000}):
            w.discovery_head = 'b' * 40
            w.discovery_started = 900
            self.assertIsNone(self.outcome(w)[0])
            self.assertEqual(w.discovery_started, 1000)

    def test_failed_review_bot_check_blocks_ready_but_not_green(self):
        comment = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        for until, expected in (('ready', 1), ('green', 0)):
            w = self.watcher(pr(comments=[comment]), None)
            w.until = until
            w.fetch_checks = lambda: {'unit': {'bucket': 'pass'},
                                      'Greptile': {'bucket': 'fail', 'link': 'bot-check'}}
            code, output = self.outcome(w)
            self.assertEqual(code, expected, output)
            if until == 'ready':
                self.assertIn('bot-check', output)

    def test_missing_bot_stays_pending(self):
        self.assertIsNone(self.outcome(self.watcher(pr(), None))[0])

    def test_visible_unresolved_thread_blocks_reviewed_head(self):
        review = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                  'commit': {'oid': HEAD}, 'id': 'r', 'body': '', 'state': 'COMMENTED', 'url': 'review'}
        code, output = self.outcome(self.watcher(pr([thread()], [review]), 'pass'))
        self.assertEqual(code, 1, output)
        self.assertIn('blocked by 1 unresolved', output)

    def test_review_or_matching_summary_allows_ready(self):
        review = {'author': {'login': 'macroscope[bot]', '__typename': 'Bot'},
                  'commit': {'oid': HEAD}, 'id': 'r', 'body': '', 'state': 'COMMENTED', 'url': 'review'}
        summary = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        for data in (pr(reviews=[review]), pr(comments=[summary])):
            code, output = self.outcome(self.watcher(data, 'skipping'))
            self.assertEqual(code, 0, output)
            self.assertIn('ready on', output)

    def test_red_required_check_rejects_otherwise_ready_evidence(self):
        summary = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        for bucket, expected in (('pass', 0), ('fail', 1)):
            with self.subTest(bucket=bucket):
                watcher = self.watcher(pr(comments=[summary]))
                watcher.fetch_checks = lambda: {'unit': {'bucket': bucket, 'link': 'check'}}
                code, output = self.outcome(watcher)
                self.assertEqual(code, expected, output)
                self.assertEqual('ready on' in output, bucket == 'pass', output)

    def test_only_exact_bot_identities_count_for_both_evidence_types(self):
        for login, kind in [('greptile-fan', 'Bot'), ('greptile[bot]', 'User'),
                            ('macroscope-fan', 'Bot'), ('macroscope[bot]', 'User')]:
            for evidence in ('review', 'summary'):
                with self.subTest(login=login, kind=kind, evidence=evidence):
                    author = {'login': login, '__typename': kind}
                    review = {'author': author, 'commit': {'oid': HEAD}, 'id': 'r',
                              'body': '', 'state': 'COMMENTED', 'url': 'review'}
                    comment = {'author': author, 'id': 's',
                               'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
                    data = pr(reviews=[review]) if evidence == 'review' else pr(comments=[comment])
                    self.assertIsNone(self.outcome(self.watcher(data, 'pass'))[0])

    def test_rerun_requires_new_evidence_for_reviews_and_summaries(self):
        author = {'login': 'greptile[bot]', '__typename': 'Bot'}
        for evidence in ('review', 'summary'):
            for when, expected in [('2026-01-01T12:00:00Z', None),
                                   ('2026-01-01T12:00:01Z', 0)]:
                with self.subTest(evidence=evidence, when=when):
                    review = {'author': author, 'commit': {'oid': HEAD}, 'id': 'r',
                              'body': '', 'state': 'COMMENTED', 'url': 'review', 'submittedAt': when}
                    comment = {'author': author, 'id': 's', 'body': 'Reviewed revision ' + HEAD,
                               'url': 'summary', 'updatedAt': when}
                    data = pr(reviews=[review]) if evidence == 'review' else pr(comments=[comment])
                    w = self.watcher(data, 'pass')
                    w.since = MODULE['timestamp']('2026-01-01T12:00:00Z')
                    w.reviewer = 'greptile'
                    self.assertEqual(self.outcome(w)[0], expected)

    def test_greptile_apps_bot_review_and_summary_are_trusted(self):
        author = {'login': 'greptile-apps[bot]', '__typename': 'Bot'}
        review = {'author': author, 'commit': {'oid': HEAD}, 'id': 'r',
                  'body': '', 'state': 'COMMENTED', 'url': 'review'}
        comment = {'author': author, 'id': 's', 'body': 'Reviewed revision ' + HEAD,
                   'url': 'summary'}
        for data in (pr(reviews=[review]), pr(comments=[comment])):
            self.assertEqual(self.outcome(self.watcher(data, 'pass'))[0], 0)

    def test_rerun_waits_for_requested_reviewer_for_both_evidence_types(self):
        for requested, other in (('greptile', 'macroscope'), ('macroscope', 'greptile')):
            for evidence in ('review', 'summary'):
                with self.subTest(requested=requested, evidence=evidence):
                    author = {'login': other + '[bot]', '__typename': 'Bot'}
                    review = {'author': author, 'commit': {'oid': HEAD}, 'id': 'r',
                              'body': '', 'state': 'COMMENTED', 'url': 'review',
                              'submittedAt': '2026-01-01T12:00:01Z'}
                    comment = {'author': author, 'id': 's', 'body': 'Reviewed revision ' + HEAD,
                               'url': 'summary', 'updatedAt': '2026-01-01T12:00:01Z'}
                    data = pr(reviews=[review]) if evidence == 'review' else pr(comments=[comment])
                    w = self.watcher(data, 'pass')
                    w.since = MODULE['timestamp']('2026-01-01T12:00:00Z')
                    w.reviewer = requested
                    self.assertIsNone(self.outcome(w)[0])
                    author['login'] = requested + '[bot]'
                    self.assertEqual(self.outcome(self.watcher_with_rerun(data, requested))[0], 0)

    def watcher_with_rerun(self, data, reviewer):
        w = self.watcher(data, 'pass')
        w.since = MODULE['timestamp']('2026-01-01T12:00:00Z')
        w.reviewer = reviewer
        return w

    def test_rerun_options_must_be_paired(self):
        for args in (['--since', '2026-01-01T12:00:00Z'], ['--reviewer', 'greptile']):
            result = subprocess.run(['python3', str(SCRIPT), '1', *args],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertIn('--since and --reviewer must be used together', result.stderr)

    def test_summary_requires_explicit_reviewed_revision(self):
        author = {'login': 'greptile[bot]', '__typename': 'Bot'}
        for body in ('See https://example.com/' + HEAD, 'Not reviewed: ' + HEAD,
                     'Reviewed revision ' + 'b' * 40):
            with self.subTest(body=body):
                comment = {'author': author, 'id': 's', 'body': body, 'url': 'summary'}
                self.assertIsNone(self.outcome(self.watcher(pr(comments=[comment]), 'pass'))[0])

    def test_ready_prints_matching_summary_url_and_verdict(self):
        comment = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD + '\nVerdict: findings',
                   'url': 'https://example.com/summary'}
        code, output = self.outcome(self.watcher(pr(comments=[comment]), 'pass'))
        self.assertEqual(code, 0, output)
        self.assertIn('https://example.com/summary', output)
        self.assertIn('Verdict: findings', output)

    def test_ready_prints_qualifying_review_url_and_verdict(self):
        for bot in ('greptile', 'macroscope'):
            with self.subTest(bot=bot):
                review = {'author': {'login': bot + '[bot]', '__typename': 'Bot'},
                          'commit': {'oid': HEAD}, 'id': 'r', 'state': 'COMMENTED',
                          'body': 'Verdict: findings', 'url': 'https://example.com/review'}
                code, output = self.outcome(self.watcher(pr(reviews=[review]), 'pass'))
                self.assertEqual(code, 0, output)
                self.assertIn('https://example.com/review', output)
                self.assertIn('Verdict: findings', output)

    def test_ready_rejects_blocked_merge_state(self):
        comment = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'current'}
        for state in ('BLOCKED', 'DRAFT', 'UNSTABLE', 'HAS_HOOKS', 'UNKNOWN', 'BEHIND', 'DIRTY'):
            with self.subTest(state=state):
                data = pr(comments=[comment])
                data['mergeStateStatus'] = state
                code, output = self.outcome(self.watcher(data, 'pass'))
                self.assertNotEqual(code, 0, output)
                self.assertNotIn('ready on', output)

    def test_green_reports_checks_only_even_when_merge_is_blocked(self):
        for state in ('DIRTY', 'BLOCKED', 'BEHIND'):
            with self.subTest(state=state):
                data = pr(threads=[thread()])
                data['mergeStateStatus'] = state
                watcher = self.watcher(data, 'pass')
                watcher.until = 'green'
                code, output = self.outcome(watcher)
                self.assertEqual(code, 0, output)
                self.assertIn('green on', output)
                self.assertNotIn('ready on', output)

    def test_actionable_merge_states_stop_before_checks_or_review(self):
        for state in ('DIRTY', 'BEHIND', 'DRAFT', 'UNSTABLE', 'HAS_HOOKS'):
            with self.subTest(state=state):
                data = pr()
                data['mergeStateStatus'] = state
                watcher = self.watcher(data, None)
                watcher.fetch_checks = lambda: {'unit': {'bucket': 'pending'}}
                code, output = self.outcome(watcher)
                self.assertEqual(code, 1, output)
                self.assertIn('merge state is ' + state, output)

    def test_blocked_waits_for_required_checks_then_rechecks_merge_state(self):
        comment = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'current'}
        for initial in ({}, {'unit': {'bucket': 'pending'}}):
            for final_state, expected in (('CLEAN', 0), ('BLOCKED', 1)):
                with self.subTest(initial=initial, final_state=final_state):
                    data = pr(comments=[comment])
                    data['mergeStateStatus'] = 'BLOCKED'
                    watcher = self.watcher(data, None)
                    watcher.fetch_checks = lambda: initial
                    code, output = self.outcome(watcher)
                    self.assertIsNone(code, output)
                    data['mergeStateStatus'] = final_state
                    watcher.fetch_checks = lambda: {'unit': {'bucket': 'pass'}}
                    code, output = self.outcome(watcher)
                    self.assertEqual(code, expected, output)
                    self.assertEqual('ready on' in output, expected == 0, output)

    def test_only_current_summary_edits_produce_current_head_events(self):
        for bot in ('greptile', 'macroscope'):
            with self.subTest(bot=bot):
                author = {'login': bot + '[bot]', '__typename': 'Bot'}
                current = {'author': author, 'id': 'current',
                           'body': 'Reviewed revision ' + HEAD + '\nVerdict: initial', 'url': 'current-url'}
                stale = {'author': author, 'id': 'stale',
                         'body': 'Reviewed revision ' + 'b' * 40 + '\nVerdict: initial', 'url': 'stale-url'}
                watcher = self.watcher(pr(comments=[current, stale]), None)
                watcher.until = 'green'
                watcher.fetch_checks = lambda: {'unit': {'bucket': 'pending'}}
                watcher.baseline = False
                with contextlib.redirect_stdout(io.StringIO()):
                    watcher.poll()
                current['body'] += '\nUpdated current'
                stale['body'] += '\nUpdated stale'
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    watcher.poll()
                self.assertIn('summary changed on', out.getvalue())
                self.assertIn('current-url', out.getvalue())
                self.assertNotIn('stale-url', out.getvalue())

    def test_ready_excludes_stale_summaries(self):
        author = {'login': 'greptile[bot]', '__typename': 'Bot'}
        comments = [{'author': author, 'id': rev[0],
                     'body': 'Reviewed revision ' + rev, 'url': url}
                    for rev, url in [(HEAD, 'current-summary'), ('b' * 40, 'stale-summary')]]
        code, output = self.outcome(self.watcher(pr(comments=comments), 'pass'))
        self.assertEqual(code, 0, output)
        self.assertIn('current-summary', output)
        self.assertNotIn('stale-summary', output)

    def test_short_revision_does_not_prove_current_head(self):
        comment = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD[:7], 'url': 'short'}
        code, output = self.outcome(self.watcher(pr(comments=[comment]), 'pass'))
        self.assertIsNone(code, output)
        self.assertNotIn('ready on', output)

    def test_summary_with_conflicting_revisions_is_not_ready(self):
        for bot in ('greptile', 'macroscope'):
            for length in (1, 2, 3, 4, 6, 7, 40):
                with self.subTest(bot=bot, length=length):
                    comment = {'author': {'login': bot + '[bot]', '__typename': 'Bot'},
                               'id': 's', 'body': 'Reviewed revision ' + HEAD + '\nReviewed revision ' + 'b' * length,
                               'url': 'ambiguous'}
                    code, output = self.outcome(self.watcher(pr(comments=[comment]), 'pass'))
                    self.assertIsNone(code, output)
                    self.assertNotIn('ready on', output)

    def test_changed_head_cannot_be_reported_ready(self):
        summary = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        w = self.watcher(pr(comments=[summary]), 'pass')
        w.fetch_head = lambda: 'b' * 40
        with self.assertRaises(MODULE['GhError']):
            self.outcome(w)

    def test_all_thread_pages_include_old_unresolved_thread(self):
        w = self.watcher(pr())
        first = pr([thread()])
        first.pop('viewer')
        first['reviewThreads']['pageInfo'] = {'hasNextPage': True, 'endCursor': 'next'}
        second = {'headRefOid': HEAD, 'reviewThreads': {'nodes': [thread(True)] * 100,
                                    'pageInfo': {'hasNextPage': False, 'endCursor': None}}}
        calls = []
        def fake_gh(args, **kwargs):
            calls.append(args)
            payload = second if 'cursor=next' in args else first
            return subprocess.CompletedProcess(args, 0, json.dumps({'data': {
                'viewer': {'login': 'me'}, 'repository': {'pullRequest': payload}}}))
        with patch.dict(Watcher.fetch_pr.__globals__, {'gh': fake_gh}):
            data = Watcher.fetch_pr(w)
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(data['reviewThreads']['nodes']), 101)
        self.assertFalse(data['reviewThreads']['nodes'][0]['isResolved'])
        summary = {'author': {'login': 'greptile[bot]', '__typename': 'Bot'},
                   'id': 's', 'body': 'Reviewed revision ' + HEAD, 'url': 'summary'}
        data['comments']['nodes'] = [summary]
        code, output = self.outcome(self.watcher(data, 'pass'))
        self.assertEqual(code, 1, output)
        self.assertIn('blocked by 1 unresolved', output)

    def test_missing_pagination_cursor_stops_fetch(self):
        w = self.watcher(pr())
        data = pr([thread()])
        data['reviewThreads']['pageInfo'] = {'hasNextPage': True, 'endCursor': None}
        response = subprocess.CompletedProcess([], 0, json.dumps({'data': {
            'viewer': {'login': 'me'}, 'repository': {'pullRequest': data}}}))
        with patch.dict(Watcher.fetch_pr.__globals__, {'gh': lambda args: response}):
            with self.assertRaises(MODULE['GhError']):
                Watcher.fetch_pr(w)


if __name__ == '__main__':
    unittest.main()
