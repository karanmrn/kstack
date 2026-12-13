---
name: astra-loop
description: Use when the user says "astra loop", "boil the ocean", "100x", "extreme creativity", "think of every possibility", or "go all out".
---

# astra-loop

## Route safety

Before dispatch, discover the available tools and exact model routes. Do not call an unlisted tool.
Do not substitute a user-requested model. Do not dispatch when cost is unknown or not authorised.
Do not dispatch when delegation is prohibited. Respect the session and per-provider concurrency limits.
Check that each required route is available before starting a fixed panel. If a required route or
capacity is unavailable, report the gap and keep the panel incomplete. A binary or requested model
is not proof that a worker started or returned a review.

A failed or timed-out worker is not a completed result. Report failed integration and do not claim completion.
Report requested, started, and completed workers separately. Include missing workers and evidence
for each result. Record unknown costs and unavailable routes without guessing.


Use GPT Astra for the hardest analysis. Keep the cheaper work with the calling agent.
Astra proposes and ranks ideas. It does not edit files.

## Budget

- Default: up to 4 rounds, more only when the user asks.
- Continue automatically while each round yields new verified ideas and the budget remains.
- Stop when a round adds no new verified ideas.
- Run one Astra worker at a time. Tell Astra not to start subagents.
- Keep a ledger for each idea: stable ID, claim, evidence, measurement, and status.
  Use proposed, verified, rejected with reason, built, or measured. Record usage only if returned.

## 1. Scope

Identify the target, the user's goal, constraints, and available evidence. For a repository,
run `git status --short` and preserve unrelated work. Record the current revision and relevant
paths. For a product, identify the accessible implementation and state what you cannot inspect.
Give Astra the hardest question and enough context to investigate it independently.

## 2. Start Astra

In T3, call `orchestrator_capabilities` only if it is listed. Pick the latest Astra unless the user named a
version. Do not hardcode an ID. Record provider, model, and effort only if exposed.
Use `delegate_task` every round (`role: "review"`, `mode: "async"`). Save `taskId`.
Use a new `clientRequestId` per round. `childThreadId` is storage, not the next target.
Do not use `t3_thread_send`, `create_threads`, or `t3_thread_launch` for review.

If T3 tools are not listed, report them unavailable. Outside T3, use a native Astra
route, such as Codex configured with an available Astra model, and keep its task ID.
In Claude Code, use a custom subagent only if it is set up to run Astra. If no route runs
Astra, report the blocker. Do not substitute a model.

Do not edit the scoped files while Astra runs. Wait for its notice. Do not poll or start a
second worker. A timeout, error, or missing reply is not a result. On failure, cancel the
worker and verify that it stopped. If it stopped, retry once with the ledger. If the retry
fails, cancel it, verify that it stopped, and report the failure. If a worker cannot be
confirmed stopped, do not retry. Report the blocker.

## 3. Round brief

Send this brief with the target, goal, constraints, relevant paths, and current revision.
T3 children receive no history. Include the ledger and changes since the previous round.

```text
Analyze and propose only. Do not edit, commit, push, or start subagents.
Target: <target> Goal: <goal> Constraints: <constraints>
Revision: <revision> Relevant paths: <paths> Prior ledger: <ledger>
Explore performance, reliability, security, buildable improvements, and wild ideas.
Read the actual code and cite file paths and lines for each claim. Identify unknowns.
For each idea, describe the impact, effort, risk, evidence, and a way to measure it.
Rank ideas by expected impact and explain the order. Do not invent measurements.
Wild ideas are encouraged. State what would have to be true for each to work.
Use stable idea IDs. Identify ideas that are new or changed since the last round.
```

## 4. Verify and choose

Check claims that you can check against the code, tests, or measurements. Record evidence
and unknowns in the ledger. Reject unsupported or unsuitable ideas with a reason. Show the
user a ranked list with impact, effort, risk, and evidence. Mark unverified claims clearly.

Build only what the user picks. Capture a baseline before each selected change. Measure
before and after using comparable conditions. Record the result and any measurement limits.
Update the ledger after verification, rejection, implementation, and measurement.

## 5. Next round and stop

If the round yields new verified ideas and the budget remains, send Astra the updated ledger,
the changes, and the measurements. Ask for new ideas or material revisions grounded in
the current target. Stop when a round adds no new verified ideas.

Report the rounds, model if exposed, ranked ideas, ledger, measurements, and unresolved
unknowns. A missing Astra response does not prove an idea works.
