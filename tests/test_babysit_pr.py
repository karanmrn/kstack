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
                self.assertIsNone(code, output)
                self.assertNotIn('ready on', output)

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
        payloads = [first, second]
        calls = []
        def fake_gh(args, **kwargs):
            calls.append(args)
            payload = payloads[len(calls) - 1]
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
