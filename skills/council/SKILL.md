---
name: council
description: Trigger this if the user says 'council'.
---

# Council

## Route safety

Before dispatch, discover the available tools and exact model routes. Do not call an unlisted tool.
Before every dispatch, check each recipient's authorisation for the request and all supplied context.
Do not send material to a recipient who is not authorised to receive it.
Do not substitute a user-requested model. Do not dispatch when cost is unknown or not authorised.
Do not dispatch when delegation is prohibited. Respect the session and per-provider concurrency limits.
Check that each required route is available before starting a fixed panel. If a required route or
capacity is unavailable, report the gap and keep the panel incomplete. A binary or requested model
is not proof that a worker started or returned a review.

A failed or timed-out worker is not a completed result. Report failed integration and do not claim completion.
Report requested, started, and completed workers separately. Include missing workers and evidence
for each result. Record unknown costs and unavailable routes without guessing.

## Audit

Audit the requested implementation and report known issues and relevant check
results. Do not edit files or address comments before or after an audit unless
the task authorises those changes. An audit-only request stays read-only.

Run three read-only delegates in parallel (one flagship model from each of
three different providers at high reasoning effort, such as Claude Opus, GPT
Sol, and Gemini Pro, or whichever models the user names).

For code reviews or `council N`, ask each delegate for a score out of 10. Tell
them to flag low-value or redundant tests and not deduct points for missing
permanent tests on narrow fixes or UI polish when proof is provided.

## Running rounds

- Verify each delegate's findings against the code as results arrive, but do
  not edit files until all delegates finish the round.
- If the task authorises fixes, fix real bugs and run fresh rounds until every
  delegate hits `N/10` (or is satisfied). Otherwise report the recommendations.
- Fight scope creep: never add tests or helpers just to chase nits or higher
  scores. If the PR size starts to grow meaningfully from review changes, stop
  immediately and check with the user.

## Reporting

Report all results in the thread. If a PR is open and the task authorises a PR
description update, edit the PR description (do not post a comment) to place
this table before the final attribution line:

```markdown
## Council review

Rounds: 2

| Delegate | Round 1 | Round 2 |
| --- | --- | --- |
| Claude Opus | 7/10 | 9/10 |
| GPT Sol | 8/10 | 10/10 |
| Gemini Pro | 7/10 | 9/10 |
```

Write `no score` if a delegate omits one; never invent a score.
