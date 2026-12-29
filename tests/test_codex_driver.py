"""Replay the app-server protocol without an account, network or model."""
import hashlib
import io
import json
from pathlib import Path
import runpy
import signal
import sys
import subprocess
from unittest.mock import Mock, patch
from types import SimpleNamespace
import tempfile
import unittest

driver = runpy.run_path(str(Path(__file__).resolve().parents[1]/'scripts/codex-driver.py'))


class CodexDriver(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name).resolve()
        self.skill = self.work/'.agents/skills/sample/SKILL.md'
        self.skill.parent.mkdir(parents=True)
        self.skill.write_bytes(b'private instructions')
        self.sha = hashlib.sha256(self.skill.read_bytes()).hexdigest()
        self.entry = dict(name='sample', path=str(self.skill), enabled=True, scope='repo')
        self.start = dict(isolatedDynamicTools=True, instructionSources=[], model='test',
                          modelProvider='openai', approvalPolicy='never',
                          thread=dict(ephemeral=True, id='thread'),
                          sandbox=dict(type='readOnly', networkAccess=False))
        self.request = dict(id=17, method='item/tool/call',
                            params=dict(threadId='thread', turnId='turn', callId='call',
                                        tool='read_skill', arguments={}))
        self.read = dict(type='dynamicToolCall', id='call', tool='read_skill', status='completed',
                         success=True, contentItems=[dict(type='inputText', text='private instructions')])
        self.begin = self.item(dict(self.read, status='inProgress', success=None, contentItems=None))
        self.begin['method'] = 'item/started'
        self.trace = {}
        self.answer_start = self.item(dict(type='agentMessage', id='msg', phase='final_answer', text=''))
        self.answer_start['method'] = 'item/started'
        self.answer_end = self.item(dict(type='agentMessage', id='msg', phase='final_answer', text='ok'))

    def item(self, data):
        return dict(method='item/completed', params=dict(threadId='thread', turnId='turn', item=data))

    def replay(self, *events, before_turn=(), after_answer=(), after_turn=(), stream=()):
        replies = [
            dict(id=1, result=dict(userAgent='test')),
            dict(id=2, result=dict(data=[dict(cwd=str(self.work), errors=[], skills=[self.entry])])),
            dict(id=3, result=self.start),
            *before_turn,
            dict(id=4, result=dict(turn=dict(id='turn'))),
            *events,
            self.answer_start, *stream, self.answer_end,
            *after_answer,
            dict(method='turn/completed', params=dict(threadId='thread', turn=dict(id='turn', status='completed'))),
            *after_turn,
        ]
        self.sent = io.StringIO()
        self.sent.close = lambda: None
        proc = SimpleNamespace(stdin=self.sent, stdout=io.StringIO(''.join(json.dumps(x)+'\n' for x in replies)))
        return driver['trial'](driver['Server'](proc), self.work, self.work/'empty', 'test', 'prompt', self.trace)

    def test_answer_does_not_prove_a_read(self):
        result = self.replay()
        self.assertEqual(result['discovered'], self.sha)
        self.assertIsNone(result['loaded'])
        self.assertNotIn('private instructions', self.sent.getvalue())
        self.assertEqual(self.replay(self.begin, self.request, self.item(self.read))['loaded'], self.sha)
        self.assertIn('private instructions', self.sent.getvalue())

    def test_reads_must_finish_before_the_answer(self):
        events = (self.begin, self.request, self.item(self.read))
        for split in range(len(events)):
            with self.subTest(split=split), self.assertRaises(ValueError):
                self.replay(*events[:split], after_answer=events[split:])
        start = self.answer_start
        with self.assertRaises(ValueError):
            self.replay(start, *events)
        self.assertEqual(self.replay(*events)['loaded'], self.sha)

    def test_unauthorised_source_or_session_aborts_before_prompt(self):
        for field, value in [('isolatedDynamicTools', False), ('model', 'other'), ('instructionSources', ['local'])]:
            with self.subTest(field=field):
                previous = self.start[field]
                self.start[field] = value
                with self.assertRaises(ValueError):
                    self.replay()
                self.assertNotIn('turn/start', self.sent.getvalue())
                self.start[field] = previous
        self.entry['path'] = str(self.work/'other.md')
        with self.assertRaises(ValueError):
            self.replay()

    def test_each_skill_request_needs_one_start_and_one_completion(self):
        done = self.item(self.read)
        for events in [(self.begin,), (self.begin, self.request, dict(self.request, id=18), done),
                       (self.request, done), (self.begin, self.request, done, self.begin, self.request, done)]:
            with self.subTest(count=len(events)), self.assertRaises(ValueError):
                self.replay(*events)

    def test_only_distinct_identified_reads_count(self):
        def events(call, rpc):
            start = self.item(dict(self.begin['params']['item'], id=call))
            start['method'] = 'item/started'
            request = dict(self.request, id=rpc, params=dict(self.request['params'], callId=call))
            return start, request, self.item(dict(self.read, id=call))

        for batch in [events(None, 1), events(' ', 1), events('a', None), events('a', True),
                      events('a', 17) + events('b', 17)]:
            with self.subTest(batch=batch), self.assertRaises(ValueError):
                self.replay(*batch)
        self.replay(*events('a', 17), *events('b', 'next'))
        self.assertEqual(self.trace['reads'], ['a', 'b'])

    def test_only_expected_notifications_for_this_turn_are_accepted(self):
        ident = dict(threadId='thread', turnId='turn')
        delta = dict(method='item/agentMessage/delta', params=dict(ident, itemId='msg', delta='ok'))
        self.assertEqual(self.replay(stream=[delta])['answer'], 'ok')
        with self.assertRaises(ValueError):
            self.replay(delta, self.begin, self.request, self.item(self.read))
        with self.assertRaises(ValueError):
            self.replay(stream=[dict(delta, params=dict(ident, itemId='other', delta='ok'))])
        with self.assertRaises(ValueError):
            self.replay(stream=[dict(delta, params=dict(ident, itemId='msg', delta='wrong'))])
        for event in [dict(delta, params=dict(ident, turnId='foreign')),
                      dict(delta, params=dict(ident, threadId='elsewhere')),
                      dict(delta, method='item/commandExecution/outputDelta'),
                      dict(method='turn/started', params=dict(threadId='thread', turn=dict(id='other'))),
                      dict(method='thread/status/changed', params=dict(threadId='other'))]:
            with self.subTest(event=event), self.assertRaises(ValueError):
                self.replay(stream=[event])

    def test_notifications_before_the_turn_response_cannot_escape_validation(self):
        started = dict(method='turn/started', params=dict(threadId='thread', turn=dict(id='turn')))
        self.assertEqual(self.replay(before_turn=[started])['answer'], 'ok')
        for event in [dict(started, params=dict(threadId='other', turn=dict(id='turn'))),
                      dict(started, params=dict(threadId='thread', turn=dict(id='earlier'))),
                      dict(method='thread/started', params=dict(thread=dict(id='other'))),
                      dict(method='unknown', params={})]:
            with self.subTest(event=event), self.assertRaises(ValueError):
                self.replay(before_turn=[event])

    def test_queued_activity_after_completion_rejects_the_receipt(self):
        for extra in [self.request, self.begin, dict(method='model/rerouted', params={})]:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.replay(after_turn=[extra])

    def test_only_server_managed_rate_limits_before_output_can_continue(self):
        info = dict(responseStreamDisconnected=dict(httpStatusCode=429))
        params = dict(threadId='thread', turnId='turn', willRetry=True, error=dict(codexErrorInfo=info))
        event = dict(method='error', params=params)
        self.assertEqual(self.replay(event)['answer'], 'ok')
        self.assertEqual(self.trace['rateLimits'], 1)
        self.assertEqual(self.replay(before_turn=[event])['answer'], 'ok')
        self.assertEqual(self.trace['rateLimits'], 1)
        for update in [dict(willRetry=False), dict(turnId='other'), dict(threadId='other'),
                       dict(error=dict(codexErrorInfo='other'))]:
            invalid = dict(event, params=dict(params, **update))
            with self.assertRaises(ValueError):
                self.replay(invalid)
            with self.assertRaises(ValueError):
                self.replay(before_turn=[invalid])
        with self.assertRaises(ValueError):
            self.replay(self.begin, event, self.request, self.item(self.read))

    def test_a_server_holding_stdout_open_has_a_shutdown_deadline(self):
        messages = [self.answer_start, self.answer_end,
                    dict(method='turn/completed', params=dict(threadId='thread',
                         turn=dict(id='turn', status='completed')))]
        script = "import signal, sys; print(sys.argv[1], flush=True); sys.stdin.read(); signal.pause()"
        observe = driver['observe']

        def deadline(*_):
            raise TimeoutError('deadline')

        previous = signal.signal(signal.SIGALRM, deadline)
        with subprocess.Popen([sys.executable, '-I', '-c', script, '\n'.join(map(json.dumps, messages))],
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as proc:
            try:
                signal.alarm(2)
                with patch.dict(observe.__globals__, SHUTDOWN_SECONDS=0.1), \
                     patch.object(signal, 'setitimer', wraps=signal.setitimer) as arm:
                    with self.assertRaises(TimeoutError):
                        observe(driver['Server'](proc), 'thread', 'turn', None, {})
                self.assertTrue(proc.stdin.closed)
                self.assertIsNone(proc.poll())
                arm.assert_called_once_with(signal.ITIMER_REAL, 0.1)
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, previous)
                proc.kill()

    def test_receipt_requires_a_clean_bounded_server_exit(self):
        (self.work/'.codex').mkdir()
        (self.work/'.codex/auth.json').touch()
        run = driver['run']
        with patch.dict(run.__globals__, trial=lambda *args: 'ok'), patch.object(subprocess, 'Popen') as spawn:
            proc = spawn.return_value.__enter__.return_value
            for outcome in (1, subprocess.TimeoutExpired('codex', 5)):
                proc.wait = Mock(side_effect=[outcome, 0])
                with self.subTest(outcome=outcome), self.assertRaises((ValueError, subprocess.TimeoutExpired)):
                    run(self.work, 'test', 'prompt', {})
            proc.wait = Mock(return_value=0)
            self.assertEqual(run(self.work, 'test', 'prompt', {}), 'ok')
            proc.wait.assert_called_once_with(timeout=5)

    def test_failed_drain_cannot_interrupt_child_cleanup(self):
        (self.work/'.codex').mkdir()
        (self.work/'.codex/auth.json').touch()
        run = driver['run']
        with patch.dict(run.__globals__, trial=Mock(side_effect=ValueError('late tool'))), \
             patch.object(subprocess, 'Popen') as spawn, patch.object(signal, 'alarm') as alarm:
            proc = spawn.return_value.__enter__.return_value
            proc.wait.side_effect = TimeoutError('shutdown deadline')
            with self.assertRaises(ValueError):
                run(self.work, 'test', 'prompt', {})
            alarm.assert_called_with(0)
            proc.kill.assert_called_once()

    def test_unverified_or_forbidden_actions_abort(self):
        with self.assertRaises(ValueError):
            self.replay(self.begin, self.request)
        self.read['contentItems'][0]['text'] = 'wrong'
        with self.assertRaises(ValueError):
            self.replay(self.begin, self.request, self.item(self.read))
        with self.assertRaises(ValueError):
            self.replay(self.item(dict(type='commandExecution')))
        with self.assertRaises(ValueError):
            self.replay(dict(method='model/rerouted', params={}))
