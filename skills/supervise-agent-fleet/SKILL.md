---
name: supervise-agent-fleet
description: Use when assigned to supervise multiple coding workers, review their pull requests or coordinate an approved merge wave.
---

If the task includes old-worktree cleanup, check for `audit-agent-worktrees` before starting work. If it is unavailable, stop and report: `npx skills add karanmrn/kstack --skill audit-agent-worktrees`. Restart the agent if required to load it. Other sibling links are references.


# Supervise an agent fleet

Assign one writer per task, branch and worktree.

## 1. Dispatch

For each task, write a brief that is complete by itself. The agent sees only the brief.

- The goal in one sentence, and the reason for it.
- Scope: what is in and what is out.
- The isolation: a fresh worktree on a new branch from the current default branch.
- Done: the exact evidence that proves the task, such as a passing test, a measured number or a screenshot.
- Publish only if the brief authorises it. For report-only work, return the report without publishing. Agents never merge.
- For visible changes, open a draft. Keep it in draft until every before and after image loads in the PR body.
- Report each phase change, including `blocked`, `needs-decision` or `done`. Include the PR URL if one exists.

Run tasks in sequence if they edit the same files.

Done when every task has a brief, a worktree and a running agent.

## 2. Watch

Read status lines. Do not poll every agent on a timer.

Track every open PR until it merges or closes. Check failures, conflicts, and review comments. Tell the user when you need a decision. Monitor free disk space and machine load as the fleet grows. Reduce concurrency when the machine is under pressure.

Before any reassignment, require an exit record or check that the previous writer process is no longer running. Silence and usage limits do not prove exit. If unsure, hold the task. Preserve all local work and give the replacement the same branch and worktree.

| Signal | Action |
|---|---|
| `working` | Leave the agent alone. |
| `needs-decision` | Decide if the brief gives you the authority. If not, ask the human. Reply and record the decision. |
| `blocked` | Read the evidence. Fix the cause or give the missing access. Do not let the agent retry the same failure. |
| No signal for a long time | Inspect the terminal. If stuck, send one steer. If that fails, check for proof of exit before reassignment. |
| Stopped on a usage limit | Require proof of exit before switching to another authorised harness. |
| `done` | Check the report or review the PR. |

## 3. Review each PR

Repeat this review after every push or rebase.

1. Read the PR on the forge. Record its full head SHA as `$reviewed`. Check that it matches the agent's latest commit.
2. Compare the full diff with the brief. Check for missing or extra changes, removed tests and weaker checks.
3. Require passing forge checks for that SHA. Hold the PR if expected checks are missing, stale or failing. Report failures and flaky checks. If the repository has no forge checks by design, run its documented local test command on the exact reviewed SHA. Record the SHA and result. Require the local test to pass. An empty check list alone does not prove that no checks are expected.
4. Check the body for repeatable before and after evidence. For visible changes, check that each expected image loads exactly once. Keep or return the PR to draft if proof fails. See [`pr-proof-images`](https://github.com/karanmrn/kstack/blob/master/skills/pr-proof-images/SKILL.md).
5. Return each finding to the agent as one concrete instruction. Require a matching diff, verified proof, passing checks or the passing local test above, and no unresolved comments before marking the PR ready.

## 4. Land a merge wave

Require explicit human approval for the wave. Merge only ready PRs.

1. Start with shared foundations, then their dependants, then independent PRs.
2. Before each subsequent merge, update the branch against the new default branch. Return conflicts to the owning agent. Repeat the full review.
3. Require the reviewed SHA at merge time. Use the project's merge method with `gh-axi pr merge "$number" --match-head-commit "$reviewed"`. If the head changes, stop and repeat the review.
4. After the wave, pull the default branch and run the full test suite once.

Merge each PR or return it with a reason. Finish only when the default branch is green.

## 5. Clean up

After a PR merges, check the worker copy for uncommitted changes, stashes, and unlanded work. Remove an idle copy only when its work is safe and the responsible tool permits removal. Preserve copies with unresolved work or active owners. Use the installed `audit-agent-worktrees` skill that passed the dependency check for old worktrees. The [public reference](https://github.com/karanmrn/kstack/blob/master/skills/audit-agent-worktrees/SKILL.md) is optional.

## Rules

- The supervisor never edits project files. Send the change to an agent.
- One writer for each branch. Never let two agents push to the same branch.
- Report failed tasks with their evidence.
