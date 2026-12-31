---
name: software-factory
description: Use when implementing a feature, fixing a bug, changing project behaviour or coordinating work from evidence to verified handoff. Skip general questions and read-only explanations.
---

# Run a software change

If you are a blind participant (`KSTACK_BLIND=1`), skip this workflow. Use only the assigned packet and any supplied isolated build inputs. A builder runs its acceptance check. A reviewer assesses the supplied change. Return the requested result privately and stop. Do not consult guides, the board, history, other answers or scores. Do not run `kstack-check` or start other agents.

The remaining steps are for the coordinator. Work in the target project. Start at the first unfinished step. A request for advice ends with advice. Follow the task's limits on edits, delegation and publication.

## Decide what to build

Read the project instructions, decisions and checks that own this behaviour. Use `design-principles` for the tradeoff, `project-goals` for the measure and `empirical-research` for the smallest useful comparison. If a guide is missing, use the project's own sources. Ask only about choices the evidence cannot settle. Keep inferred preferences separate from confirmed decisions.

Reproduce a fault before fixing it. For an uncertain idea, name a competing explanation and compare the same inputs. Freeze a neutral brief outside the checkout before comparing solutions. Replace the example with observed facts. Keep the four field names.

```text
Goal: Keep the last saved draft after a failed save.
Principle: The project requires a successful write before replacing saved data.
Evidence: Disconnecting during a save loses the previous draft.
Check: Replay the disconnect, reload and confirm a later successful save also works.
```

## Build and test

1. Trace the existing path. Use the project's own build, test and evidence commands. Keep changes within the authorised scope.
2. For two viable approaches, follow `compare-builds` before either builder starts. For one approach, make the smallest change at the rule's owner.
3. Prefer a design that prevents the error. Otherwise use a type, lint rule or behaviour test. Show the same check fail before the fix and pass afterwards. Include a valid neighbour.
4. For a new gate, plant five distinct realistic faults in disposable copies. First confirm the unmodified copy passes. Change one thing per copy. Record which check caught each fault and why. A broken setup proves nothing. Investigate survivors. Preserve human judgement and exceptions.

## Verify and hand over

Use the installed `kstack-check` at the repository root. Check `--help` for the required commands. If a command is missing, continue independent project checks and report the gap. Never claim a pass from a plan. Use the `factory` profile for all companion skills. If the task needs a missing companion, report the missing step.

1. After committing, run `kstack-check plan`. Paired comparisons already have assignments. For one build, run `kstack-check review --brief "$brief" --builder "$builder" --reviewers "$first" "$second"`.
2. For one build, inspect each generated `task.txt` before handoff. It must limit work to the assigned inputs, forbid board and checker access, and say “Stop after the private handoff.” It must request one JSON object with `verdict`, `evidence` and, for `changes`, nonempty `reproduce` steps. If any requirement is missing, stop and report the outdated client. Never edit a packet to make it pass.
3. For one build, give each independent reviewer only their packet. Set `KSTACK_BLIND=1` before launching a fresh isolated session without startup guides, automatic imports, history or shared tools. Reproduce a reported defect. Record each private answer with `kstack-check vote "$reviewer" < "$answer"`.
4. For a changed skill, follow `skill-evaluation` and run `kstack-check evaluate` with frozen positive and negative cases. Compare the proposal with the current version if one exists, and with no skill. Keep only a measured improvement. A tie or missing result cannot justify installation.
5. For a performance claim, freeze the workload and threshold before measuring. Use the project's benchmarks and `kstack-check bench`.
6. For every change, run the project checks and `kstack-check ready` on the final commit. Report missing evidence. For landing checks, follow `land-batch`. Keep project approvals, CI and release rules.
7. Report the tested revision, observable outcome, missing evidence and recovery steps. A check never grants permission to merge or deploy.
