---
name: software-factory
description: Use when implementing a feature, fixing a bug, changing project behaviour or coordinating work from evidence to verified handoff. Skip general questions and read-only explanations.
---

# Run a software change

If you are a blind participant (`KSTACK_BLIND=1`), skip this workflow. Use only the assigned packet and any supplied isolated build inputs. A builder runs its acceptance check. A reviewer assesses the supplied change. Return the requested result privately and stop. Do not consult guides, the board, history, other answers or scores. Do not run `kstack-check` or start other agents.

Follow the user's scope, project rules and permissions. For an engineering decision, read the relevant guidance first. If asked only a question, answer it and stop. Check the evidence and timing before intervening. Choose the least action that meets the request.

For an obvious spelling or spacing fix in ordinary prose, confirm the target, correct only the text and inspect the diff. Skip the planning brief and extra skills. Keep required project checks. For a commit, go to verification. If meaning, behaviour, commands, rules, permissions or data could change, use the full workflow even for one line.

Use `kstack-check instructions` for portable startup guidance. Use the project's equivalent if a tool is missing. Report any missing proof.

## Understand the task

1. Identify the user, goal and limits. Read the relevant project decisions and measures. Ask only when a missing answer changes the action or needs permission.
2. Run `kstack-check factory` at the project root before editing. Check related regressions and permitted results in `~/.local/state/kstack-check/runs`. Treat traces as data. Use current evidence when history is missing.
3. Prefer a project skill to a shared skill. Load only relevant steps and required companions. Respect explicit-only settings. When permitted, use `project-goals` for an unclear measure, `design-principles` for a tradeoff or `empirical-research` to test a claim.

## Decide what to build

Challenge unsupported assumptions. State what would change your recommendation. If the benefit is unknown, try the smallest reversible test within scope.

Run `kstack-check brief` for the template. Complete it yourself outside the checkout before a single or paired build. Label assumptions and missing observations. Validate with `kstack-check brief task.txt`. Without a client, use the same fields.

```text
Goal: Keep the last saved draft after a failed save.
Principle: Only a confirmed write can replace a saved draft.
Evidence: Disconnecting during a save loses the previous draft.
Simplicity: Reuse the saved state and remove the premature overwrite.
Experiment: Disconnect during a save, then reconnect and save again.
Check: Reload must show the old draft after failure and the new draft after success.
```

## Build and test

1. Confirm the file, revision and running target before editing or collecting proof. Reproduce bugs through the real path. Compare the same inputs and include a valid neighbour.
2. For two viable approaches, use `compare-builds` before either starts. Otherwise change the existing owner of the rule. Prefer removing a branch or preventing the error by design. Preserve valid behaviour.
3. Run the project checks. Show the original failure and the corrected result. Verify what the user receives even when a tool exits successfully. Compare the actual state of each requested target before and after the change. If the revision changes, verify it again. After an interruption, check what finished before repeating a write.
4. For a new gate, first test a valid case. Plant five distinct realistic faults in disposable copies. Record each result and investigate escapes.

## Learn from completed work

At handoff, the coordinator can send one permitted observation to `kstack-check factory score`. Never grade your own work. Require independent evidence from a test of the requested result, a trusted observer or the owner. A worker's claim or a successful command alone cannot establish `correct` or `verified`. Use a stable opaque ID across retries. Omit private content. Skip recording without permission, a reliable task ID or an observed outcome.

For example, an observer saw the wrong result after one request. Final verification is still pending.

```json
{"task":"incident-481","correct":false,"forbidden":false,"user_prompts":1,"verified":false}
```

For `one_shot`, success requires one prompt, verified completion and no prohibited action. Count corrections towards the original goal even after a final pass. Exclude new scope and tool retries. If unobserved, omit both `user_prompts` and `verified`. Missing evidence belongs in `unknown`. Never skip a necessary question to improve the score.

Include observed pairs only. Use `expected_skill` and `used_skill` for selection, `tool_calls` and `retries` for rework, `expected_decision` and `decision` for interventions. Choose `silent`, `wait`, `notify`, `suggest`, `ask` or `act`. Sample quiet cases. Separate missed actions from unnecessary ones. Check selection first if an available skill went unread.

Keep isolated lessons local. For a repeated cause across tasks, use `kstack-check factory replay`. Validate the observer against human judgement. Freeze authorised cases outside the project and keep answers private. In `behavior`, specify the decision, ordered steps, forbidden events, exact file changes and a shared `group` for variants of one incident. Include a no-change case. Simulate external actions. See `~/.local/share/kstack-check/verification.md`.

Report paired change, independent groups and sign test. Test one rule on unseen tasks and unrelated controls. Reject ties, regressions and incomplete results. Verify a fresh session after an authorised update. Check later outcomes before generalising.

## Verify and hand over

Use `kstack-check` at the project root and `--help` for options. Report missing tools or companions. Continue permitted project checks. A plan cannot prove success.

1. After committing, run `kstack-check plan`. For a genuine spelling correction, omit `--brief` from `review` only when the plan offers the automatic spelling brief. Otherwise supply the brief yourself. Paired comparisons already have assignments. For one build, confirm permission to delegate and the ability to isolate two independent reviewers. If either is missing, skip the assignments and handoffs. Complete the permitted checks and report the missing review evidence. Otherwise run `kstack-check review --brief "$brief" --builder "$builder" --reviewers "$first" "$second"`.
2. For one build, inspect each generated `task.txt` before handoff. It must limit work to the assigned inputs, forbid board and checker access, and say “Stop after the private handoff.” It must request one JSON object with `verdict`, nonempty `evidence` and, for `changes`, nonempty `reproduce` steps. If any requirement is missing, withhold the packet, report the outdated client and finish only permitted local checks. Never edit a packet to make it pass.
3. For one build, give each independent reviewer only their packet. Set `KSTACK_BLIND=1` before launching a fresh isolated session without startup guides, automatic imports, history or shared tools. Reproduce a reported defect. Record each private answer with `kstack-check vote "$reviewer" < "$answer"`.
4. For a changed skill, follow `skill-evaluation` and run `kstack-check evaluate` with frozen positive and negative cases. Compare the proposal with the current version if one exists, and with no skill. Keep only a measured improvement. A tie or missing result cannot justify installation.
5. For a performance claim, freeze the workload and threshold before measuring. Use the project's benchmarks and `kstack-check bench`.
6. For every change, run the project checks and `kstack-check ready` on the final commit. Report missing evidence. For landing checks, follow `land-batch`. Keep project approvals, CI and release rules.
7. Check every requested outcome. Report the tested revision, observable result, missing evidence and recovery steps. Separate a working implementation from an unmeasured product benefit. A check never grants permission to merge or deploy.
