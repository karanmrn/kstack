---
name: megacook
description: Use when the user says "megacook" to divide work among available AI subscriptions by task difficulty.
---

# megacook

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


The lead agent owns the result. Follow the user's scope, project rules, permission gates,
and the session's limits on delegation, spending, and parallel work.

## 1. Discover routes

In T3, call `orchestrator_capabilities` only if it is listed. Use its returned routes
and models. If the tool is not listed, report it unavailable. Outside T3, inspect
native subagents and installed CLIs, such as `claude`, `codex`, `grok`, and Cursor.
Use each tool's available model list and authentication or status checks. A binary on
PATH alone does not prove a subscription or model works. Confirm that each route can
run in this session before assigning work. Do not expose credentials.

Record each usable subscription, provider, model, tier, and route. Record unknown or
unavailable routes and their reasons. Pick the latest available model in each family,
unless the user chose a version. Do not hardcode model IDs. Use current capability
information to judge strength and cost. If strength, cost, or availability is unknown,
mark it unknown rather than inventing it.

## 2. Plan and route

Split the request into independent tasks with clear outputs and acceptance checks.
Record dependencies and run dependent tasks only after their inputs are ready. Grade
each task easy, medium, or hard based on ambiguity, consequence, and reasoning depth.
Assign hard tasks to the strongest available model, such as an Astra, Fable, or Opus
class model. Assign medium tasks to a mid-tier model and easy tasks to the cheapest
fast model. Spread suitable tasks across subscriptions to use their allowances. Do not
sacrifice the required tier merely to spread work.

If a chosen route fails or is unavailable, use another available model in the same
tier only when the user did not require the original model. Report the substitution. If no strong model is available for a hard task,
tell the user. Do not silently downgrade the task. Continue independent work that
has a suitable route. If a task cannot be split safely, keep it with the lead or
report the limitation.

## 3. Run and integrate

Choose a sensible concurrency cap from the session limits, available routes, and task
independence. Explain the tradeoffs and obtain any approval required by the user or
project before starting a large swarm. Give each worker its task, scope, output,
acceptance checks, and relevant constraints. Tell workers not to start subagents.
For code edits, give each worker an isolated copy and exclusive ownership of its
paths. Do not allow concurrent workers to edit the same copy. If isolation is not
available, serialize edits or report the blocker.

Run independent tasks in parallel within the cap. Track each worker until it returns
or fails. A timeout or missing response is not a result. Integrate completed work as
the lead. Resolve conflicts and inspect each change against its acceptance checks.
Run the relevant tests or checks on the integrated result. Report failures and any
checks that could not run.

Report a ledger with task, difficulty, subscription, model, outcome, and evidence.
Include route substitutions, unavailable routes, and unresolved work. Do not claim a
worker completed work without evidence.

See also: `astra-loop` and `sol-loop`.
