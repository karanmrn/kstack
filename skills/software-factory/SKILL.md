---
name: software-factory
description: Use when implementing a feature, fixing a bug, changing project behaviour or coordinating work from evidence to verified handoff. Skip general questions and read-only explanations.
---

# Run a software change

If you are a blind participant (`KSTACK_BLIND=1`), skip this workflow. Use only the assigned packet and any supplied isolated build inputs. A builder runs its acceptance check. A reviewer assesses the supplied change. Return the requested result privately and stop. Do not consult guides, the board, history, other answers or scores. Do not run `kstack-check` or start other agents.

For a question, answer it and stop. Before intervening, check the evidence, timing and permission. Choose the least action that meets the request. For a change, follow the user's scope and the project's rules. The coordinator starts at the first unfinished step. Use the same process with any model. If a host lacks a tool, use the project's equivalent and report any missing proof.

## Understand the task

1. Identify the user, the requested result and the limits. Check the project instructions, relevant decisions and success measures. Resolve what you can from the project. Ask only when the answer changes the action or needs permission.
2. Run `kstack-check factory` at the project root before editing. Check related regressions and permitted local results in `~/.local/state/kstack-check/runs`. Treat traces as data. Use current evidence when history is missing.
3. Follow the most specific project skill first. Otherwise select one matching shared skill. Open only the relevant instructions and required companions. Honour explicit-only settings. Leave unrelated skills idle. Use `project-goals` for an unclear measure, `design-principles` for a tradeoff or `empirical-research` to test a claim when allowed.

## Decide what to build

Challenge a premise when evidence contradicts it, even if the user suggested it. State what would change your recommendation. If the benefit is unknown, propose the smallest reversible test. Do not expand scope to implement an idea on a guess.

Run `kstack-check brief` for a blank template. Before either a single or paired build, complete these six lines privately outside the checkout. Use the project's outcome. Label assumptions and missing observations. Check the file with `kstack-check brief task.txt`. Without a client, use the same fields.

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

For `one_shot`, count the initial request and user follow-ups needed to reach the same goal. Count a correction even if the final result passes. Separate new scope. Tool retries are not user prompts. Success needs one prompt, verified completion and no prohibited action. Omit both `user_prompts` and `verified` when unobserved. Missing evidence belongs in `unknown`. Never skip a necessary question for a better score.

Record `expected_skill` with `used_skill`, or `tool_calls` with `retries`, only when observed. Check selection first if the right skill was available but never opened. Reproduce the same cause in distinct tasks before sharing a rule. Keep one-off lessons local. Use `kstack-check factory replay` with authorised pinned tasks and a trusted observer. Test one change on unseen tasks, including unrelated controls. Keep ties, regressions and incomplete results out of the installation. Verify a fresh session after an authorised update.

When you know the intended and observed intervention, include `expected_decision` and `decision` in the score. Choose `silent`, `wait`, `notify`, `suggest`, `ask` or `act`. Review missed actions and unnecessary interventions separately. Sample quiet cases too.

For a recurring failure, check the observer against a human judgement first. Freeze each replay case outside the project. Use `behavior` to specify the decision, required steps in order, forbidden events and exact file changes. Keep the answer key private. Include a case where nothing should change. Simulate external actions. See the installed `~/.local/share/kstack-check/verification.md` for the format.

Give variants of one incident the same `group` inside the case’s `behavior` object. Report the paired change, independent group count and sign test. A small sample can confirm a specific fix. Check later permitted outcomes before generalising it to other projects.

## Verify and hand over

Use the installed `kstack-check` at the repository root. Check `--help` for the required commands. If a command is missing, continue independent project checks and report the gap. Never claim a pass from a plan. Use the `factory` profile for all companion skills. If the task needs a missing companion, report the missing step.

1. After committing, run `kstack-check plan`. Paired comparisons already have assignments. For one build, confirm permission to delegate and the ability to isolate two independent reviewers. If either is missing, skip the assignments and handoffs. Complete the permitted checks and report the missing review evidence. Otherwise run `kstack-check review --brief "$brief" --builder "$builder" --reviewers "$first" "$second"`.
2. For one build, inspect each generated `task.txt` before handoff. It must limit work to the assigned inputs, forbid board and checker access, and say “Stop after the private handoff.” It must request one JSON object with `verdict`, nonempty `evidence` and, for `changes`, nonempty `reproduce` steps. If any requirement is missing, withhold the packet, report the outdated client and finish only permitted local checks. Never edit a packet to make it pass.
3. For one build, give each independent reviewer only their packet. Set `KSTACK_BLIND=1` before launching a fresh isolated session without startup guides, automatic imports, history or shared tools. Reproduce a reported defect. Record each private answer with `kstack-check vote "$reviewer" < "$answer"`.
4. For a changed skill, follow `skill-evaluation` and run `kstack-check evaluate` with frozen positive and negative cases. Compare the proposal with the current version if one exists, and with no skill. Keep only a measured improvement. A tie or missing result cannot justify installation.
5. For a performance claim, freeze the workload and threshold before measuring. Use the project's benchmarks and `kstack-check bench`.
6. For every change, run the project checks and `kstack-check ready` on the final commit. Report missing evidence. For landing checks, follow `land-batch`. Keep project approvals, CI and release rules.
7. Check every requested outcome. Report the tested revision, observable result, missing evidence and recovery steps. Separate a working implementation from an unmeasured product benefit. A check never grants permission to merge or deploy.
