"""Check the published skill instructions against evidence decision examples.

These tests check the text contract. They do not measure an agent's behaviour.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Each case names the decision and the instructions that must support it.
# A missing instruction is a failure even when the skill remains registered.
CASES = (
    ('missing no-skill baseline cannot prove improvement', 'working-agreement', (
        'Run the same tasks with the candidate, the current skill, and a no-skill baseline.',
        'If a comparison cannot run, report the missing evidence and do not claim an improvement.',
    )),
    ('a contaminated baseline is not a valid comparison', 'working-agreement', (
        'Ensure the no-skill baseline cannot load the skill under test.',
        'Keep the model, task inputs, environment, and other instructions comparable across runs.',
    )),
    ('a new skill has no current-skill baseline', 'working-agreement', (
        'For a new skill, record that the current skill does not exist.',
    )),
    ('a passing rerun does not prove a flaky test is fixed', 'flaky-test-investigation', (
        'A passing rerun does not prove a fix.',
        'If the evidence cannot establish a cause or a fair comparison, report the result as unknown.',
    )),
    ('flaky runs preserve the threshold and separate signatures', 'flaky-test-investigation', (
        'Record the sample count, failures and distinct signatures for each run condition.',
        'Compare the change with the same baseline under equivalent conditions.',
        'Keep the original threshold.',
        'Never weaken or skip a test, or retry until green, to make it pass.',
    )),
    ('a missing base cannot prove an inherited CI failure', 'ci-failure-attribution', (
        'Never call a failure pre-existing without running the base.',
        'classify it as unknown when runs cannot be compared, the base cannot run, or evidence conflicts.',
    )),
    ('different signatures do not establish an inherited failure', 'ci-failure-attribution', (
        'Compare the same failure signature on both commits.',
        'Investigate each distinct failure separately.',
    )),
    ('flakiness does not waive a required check', 'ci-failure-attribution', (
        'An intermittent result supports flakiness but does not rule out a change-caused regression.',
        'Do not waive or bypass a required check because a failure appears inherited or flaky.',
    )),
    ('a changed head makes delivery proof stale', 'delivery-verification', (
        'If the source differs, including a generated catalogue, mark affected proof stale.',
        'Run the affected checks on the integrated revision and replace the stale proof.',
    )),
    ('partial delivery evidence is unknown', 'delivery-verification', (
        'If any required comparison cannot be made, report it as unknown.',
        'Do not call the delivery verified while required proof is stale or unknown.',
    )),
    ('a red CI result cannot verify delivery', 'delivery-verification', (
        'Report CI as verified only when its result passed and its tested revision matches the merged commit.',
    )),
    ('a merge alone does not prove deployment', 'delivery-verification', (
        'A merge alone does not establish a deployment.',
        'A mismatched or unknown build invalidates the deployment claim.',
    )),
)


class EvidenceSkillContracts(unittest.TestCase):
    def test_fixture_decisions_remain_in_the_skill_contracts(self):
        for case, skill, rules in CASES:
            with self.subTest(case=case):
                text = (ROOT / 'skills' / skill / 'SKILL.md').read_text()
                for rule in rules:
                    self.assertIn(rule, text, f'{case}: missing rule in {skill}')


if __name__ == '__main__':
    unittest.main()
