---
name: full-send
description: Use when the user explicitly requests the full-send delivery workflow for a named change.
---

# Full Send

Complete the task end-to-end unattended, from current state to a merged PR,
within the permissions below.

## Permissions

- Require an explicit workflow request naming the change and
  each permitted action. A workflow name alone grants no writes, merge, force-push, or test
  permissions.
- Check the current head and the applicable project and higher-priority rules.
  Do not override project or harness restrictions, including ask-first test
  rules.
- Only perform actions the user permitted. If a required action lacks
  permission, report it and stop before that action. This applies to every step
  below and to any delegated skill.
- For "Explain what full send means" and "Prepare a draft only", do zero writes
  through this workflow. Follow the actual request instead.

## Steps

1. **Finish the change:** Create a branch if on the default branch. Make the
   smallest change that solves the goal.
2. **Prove it:** Verify every change directly (repro before/after, repo checks,
   or running the app for UI/runtime work). Delete temporary repro tests unless
   they clear the repo's testing bar.
3. **Open the PR:** Rebase onto the latest default branch and open a real PR
   (not a draft) with a short problem/fix summary, a Verification note
   (`Tests kept: none` is fine), and your model/harness blurb. Attach
   screenshots when they help and you have a way to upload them.
4. **Babysit to green:** Once the PR is filed, use `babysit-pr`
   (`watch_pull_request` in T3 Code) to stay active through CI and review bots
   for the permitted steps. Prove any fixes before pushing.
5. **Merge:** When the merge gate passes and merge is permitted, merge via the
   repo's normal method (never `--admin`). If a merge queue or auto-merge is
   used, wait until GitHub shows the PR as merged.
6. **Report:** Share the PR link, merge commit, proof, and decisions made.

## Merge gate

All true on the latest commit:

- Proof covers every change in the diff.
- Required checks are green and review bots finished (each finding fixed or
  dismissed with a reason; ignore bot "needs human review" stamps if confident).
- No human review still requests changes.
- Branch is up to date with the default branch and mergeable (`BEHIND` or
  `DIRTY` means rebase and re-verify).

## Asking the user

If blocked (cannot prove the change, merge gate cannot pass, ambiguous goal,
obsolete PR, or an action the user did not permit such as prod/data deletion),
stop watching the PR and use the harness question tool with the PR link,
blocker, and options (recommendation first). Decide everything else within the
granted permissions yourself and list those calls in the final report.

If no question tool is available, or the tool returns no answer, take the safe
path: leave the PR open and unmerged, and start your final message with the
question.
