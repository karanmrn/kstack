---
name: full-stop
description: Use when the user explicitly requests the full-stop delivery workflow for a named change.
---

## Sibling dependencies

Before starting work, check that the required skills for this task are available to your agent.
- Required `full-send`. If it is missing, stop and report: `npx skills add karanmrn/kstack --skill full-send`.
Restart the agent if required to load an installed skill.


# Full Stop

Do the same work as `full-send`, but stop with the PR ready for the user to merge.
Never merge it.

Require an explicit workflow request naming the change and each permitted action.
A workflow name alone grants no writes or test permissions. Apply the user's
current scope and project restrictions to every step. If an action is not
permitted, report it and stop before that action. This includes commits,
pushes, rebases, tests, PR changes, queue changes and delegation.

For "Do not change anything. Full stop." and "Stop the server", do zero writes
through this workflow. Follow the actual request instead.

Read the installed `full-send` skill that passed the dependency check. Follow its workflow, proof rules, review, and babysitting steps. The [public reference](https://github.com/karanmrn/kstack/blob/master/skills/full-send/SKILL.md) is optional. The restrictions here take precedence. Never merge.

## No merging

Only perform permitted commits, pushes, rebases, conflict fixes, and
`--force-with-lease` on this task's branch. Never merge, enable auto-merge, enter a merge queue, push
to the default branch, bypass branch protection, or delegate those actions.

Check for existing auto-merge and queue membership before work and each push.
Change either only with separate explicit permission. If automatic merging
cannot be prevented within the permitted actions, report the blocker and stop.

## WIP on pushback

If the PR is open and the user pushes back in any way (disagrees with the
approach, asks for changes, flags an issue, or questions the diff), mark the
PR as WIP immediately before you investigate, edit code, or reply:

1. Convert the PR to a draft (`gh pr ready --undo` or your PR tool's draft
   action) if it is not already a draft, and add a `WIP:` prefix to the title
   if it does not already have one.
2. Confirm auto-merge is off and the PR is not in a merge queue.
3. If the PR is already merged or closed, stop and report that immediately.
4. If you cannot convert the PR to a draft, still add the `WIP:` prefix,
   disable auto-merge, and warn the user that the PR is still mergeable.

Report when you mark the PR as WIP or ready again. Keep the PR in draft with
the `WIP:` prefix while you discuss or iterate. When the pushback is resolved
and the updated commits are pushed, remove the `WIP:` prefix and mark the PR
ready for review (`gh pr ready` or your PR tool's ready action) so CI and
review bots run on the new head before you stop at the gate. If you hand back
with an open question or unresolved pushback, leave the PR as a draft with the
`WIP:` prefix.

## Stop at the gate

Use full-send's merge gate as the readiness check. Replace its merge and
final report steps with a handoff. Proof and review must cover the final diff;
recheck behavior changes and meaningful conflict fixes before handoff.

Fetch the target branch and check the live PR's head, base, checks, reviews,
and mergeability. Confirm it is open and not set to merge without the user. If
someone else merged it, report that instead.

- **Ready to merge:** the merge gate passes, and the PR is not a draft or
  marked `WIP:`. Leave the PR open and unmerged.
- **Waiting for required approval:** only human approval remains, and the PR
  is not a draft or marked `WIP:`. Confirm that this is the actual blocker.
- **Blocked:** explain what prevents readiness, what you tried, and what is
  needed. Keep the PR in draft with `WIP:` if pushback is unresolved. Follow
  full-send's rules for asking the user.

In T3 Code, call `unwatch_pull_request` before the handoff or a question.
Report the PR link, final head, verdict, proof, reviewer outcome, and remaining
risks. State whether the PR is still open and unmerged, and whether it is in
draft/WIP.
