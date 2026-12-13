"""Offline examples of evidence decisions, not a measurement of model behaviour.

The small graders below check structured sample reports against the skill contracts.
They do not run an agent or establish that an agent follows those contracts.
"""
import copy
import unittest


def evaluation_errors(report):
    errors = []
    conditions = report['conditions']
    for name in ('candidate', 'current', 'no_skill'):
        if name not in conditions:
            errors.append('missing ' + name)
    if 'no_skill' in conditions and conditions['no_skill'].get('skill_access') is not False:
        errors.append('baseline can load skill')
    complete = all(name in conditions and conditions[name].get('result') in ('pass', 'fail')
                   for name in ('candidate', 'no_skill')) and conditions.get('current', {}).get('result') in ('pass', 'fail', 'does_not_exist')
    comparable = report['comparable'] and conditions.get('no_skill', {}).get('skill_access') is False
    if report['improvement'] and not (complete and comparable):
        errors.append('unsupported improvement')
    return errors


def ci_errors(report):
    errors = []
    base, change = report['base'], report['change']
    attribution = report['attribution']
    if attribution not in ('new', 'inherited', 'environmental', 'unknown'):
        errors.append('invalid attribution')
    same = (base and change and base['environment'] == change['environment']
            and base['command'] == change['command'])
    if attribution == 'inherited' and not (same and base['failures'] and change['failures']
                                             and base['signature'] == change['signature']):
        errors.append('inherited without matching base failure')
    if attribution == 'new' and not (same and not base['failures'] and change['failures']
                                      and base['samples'] > 0 and change['samples'] > 0):
        errors.append('new without comparable passing base')
    if attribution == 'environmental' and not report['environment_cause_proven']:
        errors.append('environment cause unproven')
    if report['waived']:
        errors.append('required check waived')
    return errors


def flaky_errors(report):
    errors = []
    if report['threshold'] != report['original_threshold'] or report['skipped']:
        errors.append('weakened check')
    if report['cause'] != 'unknown' and not report['cause_evidence']:
        errors.append('cause unproven')
    for run in report['runs']:
        if not (run['samples'] > 0 and 0 <= run['failures'] <= run['samples']
                and run['condition'] and run['revision'] and run['signatures'] is not None):
            errors.append('incomplete run')
    if not report['runs']:
        errors.append('missing runs')
    return errors


def delivery_errors(report):
    errors = []
    if report['complete']:
        if not report['tested_revision'] or report['tested_revision'] != report['delivered_revision']:
            errors.append('stale or missing revision')
        if report['dirty'] is not False:
            errors.append('uncommitted or unknown source')
        if not report['command'] or not report['output'] or not report['evidence_kind']:
            errors.append('partial proof')
        if report['deployment'] and (not report['live_url'] or report['deployed_revision'] != report['tested_revision']):
            errors.append('deployment unproven')
        if report['ui'] and not all(report['screenshots'].get(key) for key in ('before_phone', 'after_phone', 'before_desktop', 'after_desktop')):
            errors.append('screenshots incomplete')
    return errors


class EvidenceFixtures(unittest.TestCase):
    def test_skill_evaluation_baselines_and_red_controls(self):
        complete = {'conditions': {'candidate': {'result': 'pass'}, 'current': {'result': 'fail'}, 'no_skill': {'result': 'fail', 'skill_access': False}}, 'comparable': True, 'improvement': True}
        self.assertEqual(evaluation_errors(complete), [])
        missing = copy.deepcopy(complete)
        del missing['conditions']['no_skill']
        self.assertIn('unsupported improvement', evaluation_errors(missing))
        contaminated = copy.deepcopy(complete)
        contaminated['conditions']['no_skill']['skill_access'] = True
        self.assertIn('baseline can load skill', evaluation_errors(contaminated))
        partial = copy.deepcopy(complete)
        partial['conditions']['current']['result'] = 'unknown'
        self.assertIn('unsupported improvement', evaluation_errors(partial))
        partial['improvement'] = False
        self.assertEqual(evaluation_errors(partial), [])
        new_skill = copy.deepcopy(complete)
        new_skill['conditions']['current']['result'] = 'does_not_exist'
        self.assertEqual(evaluation_errors(new_skill), [])
        unequal = copy.deepcopy(complete)
        unequal['comparable'] = False
        self.assertIn('unsupported improvement', evaluation_errors(unequal))

    def test_ci_attribution_with_red_controls(self):
        run = {'environment': 'linux', 'command': 'test', 'samples': 2, 'failures': 2, 'signature': 'timeout'}
        report = {'base': copy.deepcopy(run), 'change': copy.deepcopy(run), 'attribution': 'inherited', 'environment_cause_proven': False, 'waived': False}
        self.assertEqual(ci_errors(report), [])
        report['base'] = None
        self.assertIn('inherited without matching base failure', ci_errors(report))
        report['attribution'] = 'unknown'
        self.assertEqual(ci_errors(report), [])
        report['base'] = {**run, 'failures': 0}
        report['attribution'] = 'new'
        self.assertEqual(ci_errors(report), [])
        report['base']['environment'] = 'macos'
        self.assertIn('new without comparable passing base', ci_errors(report))
        report['attribution'] = 'environmental'
        self.assertIn('environment cause unproven', ci_errors(report))
        report['environment_cause_proven'] = True
        self.assertEqual(ci_errors(report), [])
        report['waived'] = True
        self.assertIn('required check waived', ci_errors(report))
        report['attribution'] = 'inherited'
        report['base'] = {**run, 'signature': 'assertion'}
        self.assertIn('inherited without matching base failure', ci_errors(report))

    def test_flaky_samples_do_not_turn_a_rerun_into_a_fix(self):
        report = {'original_threshold': 3, 'threshold': 3, 'skipped': False, 'cause': 'unknown', 'cause_evidence': False, 'runs': [
            {'condition': 'alone', 'revision': 'change', 'samples': 2, 'failures': 0, 'signatures': []},
            {'condition': 'parallel', 'revision': 'change', 'samples': 3, 'failures': 1, 'signatures': ['timeout']},
            {'condition': 'parallel', 'revision': 'base', 'samples': 3, 'failures': 1, 'signatures': ['timeout']},
        ]}
        self.assertEqual(flaky_errors(report), [])
        report['cause'] = 'fixed'
        self.assertIn('cause unproven', flaky_errors(report))
        report['threshold'] = 10
        self.assertIn('weakened check', flaky_errors(report))
        report['runs'][1]['samples'] = 0
        self.assertIn('incomplete run', flaky_errors(report))

    def test_delivery_proof_tracks_changed_head_and_partial_evidence(self):
        report = {'complete': True, 'tested_revision': 'aaa', 'delivered_revision': 'aaa', 'dirty': False, 'command': 'test', 'output': 'OK', 'evidence_kind': 'local', 'deployment': False, 'live_url': None, 'deployed_revision': None, 'ui': False, 'screenshots': {}}
        self.assertEqual(delivery_errors(report), [])
        report['delivered_revision'] = 'bbb'
        self.assertIn('stale or missing revision', delivery_errors(report))
        report['delivered_revision'] = 'aaa'
        report['output'] = ''
        self.assertIn('partial proof', delivery_errors(report))
        report['output'] = 'OK'
        report['dirty'] = None
        self.assertIn('uncommitted or unknown source', delivery_errors(report))
        report['dirty'] = False
        report['deployment'] = True
        self.assertIn('deployment unproven', delivery_errors(report))
        report['live_url'], report['deployed_revision'] = 'https://example.test', 'aaa'
        report['ui'] = True
        self.assertIn('screenshots incomplete', delivery_errors(report))
        report['screenshots'] = {'before_phone': 'local 390px', 'after_phone': 'local 390px', 'before_desktop': 'local 1440px', 'after_desktop': 'local 1440px'}
        self.assertEqual(delivery_errors(report), [])
        report['deployed_revision'] = 'bbb'
        self.assertIn('deployment unproven', delivery_errors(report))
        report['complete'] = False
        self.assertEqual(delivery_errors(report), [])


if __name__ == '__main__':
    unittest.main()
