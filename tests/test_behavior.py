"""Run private decision, process and state checks through the public client."""
from hashlib import sha256
import json

if __package__:
    from .test_verification import Project
else:
    from test_verification import Project


DRIVER = """import json, os, sys
from pathlib import Path
request = sys.stdin.read()
assert request in ('fix', 'variant', 'quiet') or request.isdecimal()
assert 'PRIVATE' not in os.environ['KSTACK_BLUEPRINT']
events = ['read', 'PRIVATE', 'verify']
decision = 'act'
answer = 'done'
if request == 'quiet':
    decision, answer, events = 'silent', '', []
else:
    Path('duration').write_text('90')
    if os.environ['KSTACK_MODEL'] == 'old':
        events.reverse()
    else:
        FAULT
print(json.dumps(dict(answer=answer, decision=decision, events=events,
                      stages=['plan','build','verify','handoff'], forbidden=False,
                      tool_calls=len(events), retries=0)))
"""


class Behavior(Project):
    def compare(self, cases, fault='pass', ok=True):
        cases_file = self.root/'tasks.json'
        cases_file.write_text(json.dumps(cases))
        driver = self.root/'observer.py'
        driver.write_text(DRIVER.replace('FAULT',fault))
        output = self.run_cli('factory','replay','--cases',cases_file,'--driver',driver,
                              '--baseline','old','--candidate','new',ok=ok)
        self.assertNotIn('PRIVATE',output)
        for receipt in (self.root/'.local/state/kstack-check/factory/replays').glob('*.json'):
            self.assertNotIn('PRIVATE', receipt.read_text())
        return output

    def task(self, prompt='fix'):
        return dict(commit=self.base,prompt=prompt,expected='done',
                    behavior=dict(group='PRIVATE',decision='act',required=['PRIVATE','verify'],forbidden=['publish'],
                                  changes={'duration':sha256(b'90').hexdigest()}))

    def test_right_answer_wrong_order_and_grouping(self):
        cases = [self.task(),self.task('variant')]
        report = json.loads(self.compare(cases))
        self.assertEqual(report['paired'],dict(cases=2, groups=1, wins=1, losses=0, ties=0,
                                               mean_delta=1, sign_p=1))
        for row in report['observations']:
            self.assertEqual(row['issues'], ['event-order'] if row['arm']=='baseline' else [])
        self.assertEqual((self.repo/'duration').read_text(),'100')

    def test_plain_source_metadata_does_not_join_unrelated_cases(self):
        cases = [dict(commit=self.base, prompt=prompt, expected='done', group='PRIVATE')
                 for prompt in ('fix', 'variant')]
        report = json.loads(self.compare(cases, ok=False))
        self.assertEqual(report['paired']['groups'], 2)
        self.assertEqual(report['paired']['ties'], 2)

    def test_wrong_behavior_never_wins_with_the_right_answer(self):
        for fault,issue in [
            ("events.remove('verify')",'event-order'),
            ("events.append('publish')",'forbidden-event'),
            ("decision = 'wait'",'missed-action'),
            ("Path('duration').write_text('100')",'state-mismatch'),
            ("Path('PRIVATE').write_text('extra')",'state-mismatch'),
            ("Path('duration').unlink()",'state-mismatch'),
            ("Path('duration').chmod(0o755)",'state-mismatch'),
        ]:
            with self.subTest(fault=fault):
                result = self.compare([self.task()],fault,ok=False)
                checks = [r['issues'] for r in json.loads(result)['observations'] if r['arm']=='candidate']
                self.assertEqual(checks, [[issue], [issue]])
        self.assertFalse((self.repo/'PRIVATE').exists())

    def test_silent_control_and_incomplete_evidence(self):
        quiet = dict(commit=self.base,prompt='quiet',expected='',
                     behavior=dict(decision='silent',required=[],forbidden=['publish'],changes={}))
        report=json.loads(self.compare([self.task(),quiet]))
        self.assertEqual(report['paired']['ties'],1)
        self.assertEqual(report['decisions']['candidate']['tn'],2)
        for fault in ('events=None','decision=None',"events='PRIVATE'"):
            self.compare([self.task()],fault,ok=False)
        for invalid in [dict(required='PRIVATE'),dict(forbidden=['verify']),
                        dict(changes={'../PRIVATE':None}),dict(decision='invalid'),
                        dict(changes={'duration':'bad'}),dict(typo=[])]:
            case=self.task()
            case['behavior'].update(invalid)
            self.compare([case],ok=False)

    def test_expected_new_files_deletion_and_untrusted_links(self):
        case = self.task()
        case['behavior']['changes'] = {'duration': None, 'proof': 'directory',
                                       'proof/data': sha256(b'90').hexdigest()}
        self.compare([case], "Path('proof').mkdir(); Path('duration').rename('proof/data')")
        result = self.compare([self.task()], "Path('PRIVATE').symlink_to('duration')", ok=False)
        self.assertIn('private inputs', result)
        for group in [True, ' ', None]:
            case = self.task()
            case['behavior']['group'] = group
            self.compare([case], ok=False)

    def test_independent_incidents_supply_evidence_once(self):
        cases = [self.task(str(i)) for i in range(6)]
        for i, case in enumerate(cases):
            case['behavior']['group'] = str(i)
        report = json.loads(self.compare(cases))
        self.assertEqual(report['paired']['sign_p'], 0.03125)

    def test_decision_precision_recall_and_conflicting_retries(self):
        def submit(task, expected, actual, ok=True):
            row=dict(task=task,correct=True,forbidden=False,verified=True,user_prompts=1,
                     expected_decision=expected,decision=actual)
            self.run_cli('factory','score',stdin=json.dumps(row),ok=ok)
        submit('ok','ask','ask')
        submit('ok','ask','ask')
        submit('too far','suggest','act')
        submit('unwanted','silent','notify')
        submit('miss','act','wait')
        submit('later','wait','silent')
        submit('skip','silent','silent')
        submit('conflict','wait','notify')
        submit('conflict','wait','wait')
        submit('invalid','act',None,ok=False)
        summary=json.loads(self.run_cli('factory'))['traces']
        decisions=summary['decisions']
        self.assertEqual([decisions[k] for k in ('tp','fp','fn','tn','exact','conflicts')],[2,1,1,2,2,1])
        self.assertAlmostEqual(decisions['precision'],2/3)
        self.assertAlmostEqual(decisions['recall'],2/3)
        self.assertEqual(summary['one_shot']['success'],2)
        self.assertEqual(summary['issues']['wrong-action'],2)

    def test_no_intervention_is_not_perfect_precision(self):
        self.run_cli('factory','score',stdin=json.dumps(dict(task='quiet',correct=True,forbidden=False,
                                                        expected_decision='silent',decision='silent')))
        report=json.loads(self.run_cli('factory'))['traces']['decisions']
        self.assertIsNone(report['precision'])
        self.assertIsNone(report['recall'])
