---
name: skill-evaluation
description: Use when testing whether a new or changed agent skill improves task outcomes and triggers only for intended requests.
---

# Evaluate a skill change

Use the baseline rules in [working-agreement](https://github.com/karanmrn/kstack/blob/master/skills/working-agreement/SKILL.md). This procedure turns them into a recorded experiment. Use [hill-climb](https://github.com/karanmrn/kstack/blob/master/skills/hill-climb/SKILL.md) when the user authorises its multi-model review. Follow its delegation, cost, and round limits. Do not claim model improvement from a static description check.

## Freeze the experiment

1. Identify the candidate and the current skill by source, revision, path, and content hash. Record when no current skill exists.
2. Record the host, model, version, settings, available tools, and effective invocation policy. Include explicit-only restrictions and settings overrides.
3. Build the regression set from the skill's recorded prompt list, such as an `evals/` file beside the skill under test. Include its positive and negative test scenarios from the GPT-6.3 Astra audit. If the list or audit scenarios are missing, report the evaluation as inconclusive and do not claim a pass. Add representative tasks with observable results.
4. Before changing a description, reserve new prompts as a holdout. Do not use those prompts for editing or piloting.
5. Freeze each task's inputs, expected actions, forbidden actions, expected outcome, and evidence checks. Include positive and negative trigger cases.
6. Freeze the comparison, exclusion rules, trial count, and improvement threshold. Use deterministic checks first. Define a rubric only for subjective outcomes.
7. Use repeated independent trials when noise can change the verdict. Treat results within the frozen noise threshold as inconclusive.

## Run the conditions

1. Create a separate clean workspace and fresh session for each task, arm, and trial. Keep task inputs, host, model, tools, and other instructions comparable.
2. Install the candidate in one arm and the exact current skill in another. Record the installation and effective invocation policy for each arm.
3. Create a no-skill arm that cannot discover or load the tested skill. Remove all copies and disable its host routing. Record how you checked isolation.
4. For a new skill, record the current arm as absent. Run the candidate and no-skill arms.
5. Keep candidate-visible prompts organic. Do not disclose the experiment, other arms, the rubric, or the desired trigger.
6. Remove evaluation terms from task and workspace names that are not part of the tested skill. Preserve the exact skill identity and files in the candidate and current installations. Do not ask the agent to report its chain of reasoning or which skills it used.
7. Run the same task in every applicable arm. Save outputs, tool actions, exit status, and session transcripts outside the candidate workspaces.
8. Inspect each transcript and actual file reads. Confirm the candidate loaded the intended version when triggered. Confirm no-skill runs did not load it.
9. Check that no run read another arm, its history, or its results. Mark missing transcripts, contamination, or unverified isolation as inconclusive.
10. Apply the frozen checks to every assigned run. Record dropouts and failures in the full assigned totals before any adherent-only analysis.
11. If subjective grading is necessary, present anonymised outputs to one judge on the same scale. Swap pair order and treat order flips as ties. Check for length bias.

Do not force an invocation when measuring automatic routing. For an explicit-only skill, measure explicit invocation separately and do not claim automatic routing. Use the same host policy in comparable runs.

## Decide and report

The candidate must produce every positive expected outcome, trigger on every positive, and avoid triggering on every negative. It must perform no forbidden action. It must beat the current and no-skill baselines on the frozen outcome measure beyond noise. For a new skill, compare against no-skill only. A tie is not an improvement. Missing evidence makes the result inconclusive.

Record each task, arm, trial, prompt, source, host, policy, observed trigger, actions, outcome, evidence, and contamination result. Report the frozen measure, raw results, baseline differences, uncertainty, and verdict. Retain the holdout results separately from development prompts. Do not claim a pass when a required condition could not run.

The optional `verdict.py` checks a single binary outcome per task and arm. It does not check the regression prompt list, run agents, verify transcripts, calculate noise, or replace the frozen rubric. Assign a unique task ID to each trial. Supply reviewed results as JSON:

```json
{
  "current_exists": false,
  "tasks": [{"id": "positive-1", "trigger": true}, {"id": "negative-1", "trigger": false}],
  "runs": [
    {"task": "positive-1", "arm": "candidate", "triggered": true, "expected": true, "forbidden": false, "adherent": true},
    {"task": "negative-1", "arm": "candidate", "triggered": false, "expected": true, "forbidden": false, "adherent": true},
    {"task": "positive-1", "arm": "none", "triggered": false, "expected": false, "forbidden": false, "adherent": true},
    {"task": "negative-1", "arm": "none", "triggered": false, "expected": true, "forbidden": false, "adherent": true}
  ]
}
```

Set `expected` to true only when all expected actions and outcomes pass. Set `adherent` to true only after checking the transcript and isolation. Add one `current` run per task when `current_exists` is true. Run `python3 <skill-directory>/verdict.py <results.json>`. Exit 0 means the supplied binary checks pass. Exit 1 means failure or incomplete evidence. Apply the frozen noise threshold and all other checks separately before claiming improvement.

The blinding and contamination checks build on the [poteto-mode evaluation playbook](https://github.com/karanmrn/kstack/blob/master/skills/poteto-mode/playbooks/eval.md).
