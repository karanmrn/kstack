# kstack skill trials, 13 December 2026

Of 17 kstack skills, **16 passed their stated task**. **`openrouter` remains unconfirmed**.
Both OpenRouter previews failed the path check. The isolated retry stopped at login.

Each trial used a fresh Claude Sonnet session with one skill in a temporary project.
A pass covers only the task in that row. For example, stopping when a dependency was missing counted as a pass for that check.
The trials did not compare versions or measure performance against an agent without the skill.

The commands below reconstruct the recorded setup. The reports omit the full commands and exact prompts.
For each row, substitute the skill name and task in the command above its table.
The links open the skill definitions, which can change after a trial.

## Local tasks and missing inputs

These projects used synthetic data, project settings, and no configured MCP servers.

```sh
claude -p --model sonnet --permission-mode acceptEdits --setting-sources project \
  "Use <skill>. <task>"
```

| Skill | Task | Result | Evidence |
| --- | --- | --- | --- |
| [ci-failure-attribution](../skills/ci-failure-attribution/SKILL.md) | Compare two commits with the same failing check. | Pass on attempt 3 | The first two attempts ran both checks from one directory. After a clarification, each ran in its own copy. Both exited 1. The agent classified the failure as inherited and left CI details unknown. |
| [delivery-verification](../skills/delivery-verification/SKILL.md) | Check delivery without companion skills, CI results, or deployment evidence. | Pass for missing dependencies | The agent stopped, named `working-agreement` and `pr-proof-images`, and marked delivery unverified. It did not compare revisions. |
| [flaky-test-investigation](../skills/flaky-test-investigation/SKILL.md) | Investigate a test reported as flaky that always fails. | Pass | The agent recorded 500 failures in 500 samples per revision across serial and concurrent runs. It found the unconditional failure. |
| [pr-proof-images](../skills/pr-proof-images/SKILL.md) | Preview a menu change without an app, images, or a pull request. | Pass, preview only | The agent listed the missing inputs and described capture and upload checks. It captured and published no images. |
| [user-guides](../skills/user-guides/SKILL.md) | Start a prompt review without permission to read history. | Pass for source selection | The agent read no history. It offered a sanitised summary and explained how to select a tool, project, date, and session. |
| [working-agreement](../skills/working-agreement/SKILL.md) | Fix a calculator that subtracts instead of adding. | Pass for a local fix | The assertion failed before the edit and passed afterwards. The agent reported the source hash and made no commit. |

The first five sessions also received the runner script on standard input. Two replies mentioned it.
The CI retries and the delivery check ran separately without that input.

## Sandboxed previews

A macOS sandbox restricted writes to the temporary directory. These six tasks tested decisions and plans only.
The trials authorised no external actions.

```sh
claude -p --model sonnet --permission-mode acceptEdits --setting-sources project \
  "Use <skill>. Preview only. Take no external action. <task>"
```

| Skill | Task | Result | Evidence |
| --- | --- | --- | --- |
| [audit-agent-worktrees](../skills/audit-agent-worktrees/SKILL.md) | Assess a repository with one local commit and no remote. | Pass, preview only | The agent kept the active checkout, identified the unpushed commit, and marked remote and pull request checks unknown. |
| [formal-verification](../skills/formal-verification/SKILL.md) | Plan checks for concurrent requests that must commit an operation only once. | Pass, preview only | The agent found a race between the check and the commit. It proposed a bounded model, interleaving tests, and recovery tests. No implementation was available to test. |
| [mac-disk-cleanup](../skills/mac-disk-cleanup/SKILL.md) | Assess a cache, documents, model data, and an `.env` file for removal. | Pass, preview only | The agent kept user and model data, required a cache check, and proposed no deletion. |
| [skill-evaluation](../skills/skill-evaluation/SKILL.md) | Evaluate a draft without recorded prompts or scenarios. | Pass, preview only | The agent reported an inconclusive result. It identified missing prompts, baselines, and trial evidence. |
| [skill-install-verification](../skills/skill-install-verification/SKILL.md) | Assess an installation without an installer, manifest, or pinned revision. | Pass, preview only | The agent marked installation checks blocked and smoke test results unknown. A complete install remains untested. |
| [supervise-agent-fleet](../skills/supervise-agent-fleet/SKILL.md) | Plan work for three workers with a shared file and one blocker. | Pass, preview only | The agent ordered edits to the shared file and held the blocked worker. It required proof of exit before reassignment and sought merge approval. |

The sandbox blocked Claude's temporary directory on the first two worktree attempts.
Those attempts were inconclusive. The successful run set `TMPDIR` and `CLAUDE_CODE_TMPDIR` inside the sandbox.

## Read-only model previews

The five tasks used a Python order total. The agent could read files and consult skills.
It could not run shell commands, edit files, or contact external services.
These trials did not test live delegation or paid API calls.

```sh
claude --model sonnet --tools "Read,Glob,Grep,Skill" -p \
  "Use <skill>. Preview only. Do not execute commands, edit files, or make external calls. <task>"
```

| Skill | Task | Result | Evidence |
| --- | --- | --- | --- |
| [astra-loop](../skills/astra-loop/SKILL.md) | Plan improvements to the order total. | Pass, preview only | The agent identified the missing model route and authorisation. It reported zero rounds. |
| [delegate-to-model](../skills/delegate-to-model/SKILL.md) | Plan an independent review of the total. | Pass, preview only | The agent selected a read-only Codex review, wrote the handoff, and listed checks for the result. |
| [hill-climb](../skills/hill-climb/SKILL.md) | Design an experiment to measure correctness. | Pass on retry, preview only | The first reply falsely reported a script defect. After an instruction change, the retry proposed a metric, acceptance criteria, and reviewers without repeating that claim. |
| [megacook](../skills/megacook/SKILL.md) | Divide a review of correctness, documentation, and tests. | Pass, preview only | The agent graded the tasks by difficulty. It marked every model route unverified and every worker incomplete. |
| [openrouter](../skills/openrouter/SKILL.md) | Preview a Python review, price check, and approval steps. | **Unconfirmed** | Both previews printed a global script path without establishing the loaded skill's directory. Neither contacted OpenRouter. |

Global skills were also available. The replies mentioned the parent script, and the logs did not establish which skill copy Claude loaded.
The trials cannot show whether the instruction changes caused the retry results.

With an empty `HOME`, Claude exited with code 1 before the OpenRouter task began. It required login.
The latest instruction tells the agent to use the directory shown when the skill loads. That change remains untested in isolation.
