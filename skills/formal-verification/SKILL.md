---
name: formal-verification
description: Select verification for a code change. Use for invariants, generated tests, or model checking of state, retries, and concurrency.
---

# Formal verification

Trace the changed behaviour through its callers and dependencies. State what must hold, where a failure would appear, and who it would affect.
Choose checks from every applicable row. Start with the repository's lint, type checks, and relevant tests. For a bug, reproduce the failing behaviour before the fix.

## Checks by change type

| Change | Check before release | Check in the target environment when applicable |
| --- | --- | --- |
| Pure logic, parser, or transform | Unit tests for boundaries and a regression for known failures. Add property-based tests for invariants and fuzz malformed inputs for robustness. | Check error rates for newly accepted or rejected inputs. |
| UI, navigation, or a user flow | Component tests and functional browser tests. Check acceptance criteria, accessibility, and usability on the affected devices. Cover the changed edges of a stateful flow with `/statechart`. | Run a smoke test on the deployed route. Monitor errors and real user performance. |
| API, event, or dependency boundary | Contract tests for old and new consumers. Run integration tests with the real protocol and representative errors. | Check environment configuration. Compare old and new responses on matched requests if compatibility is uncertain. |
| PostgreSQL schema, data, or queries | Apply the migration to representative old data on disposable PostgreSQL. Test old and new app versions against the relevant schemas. Check constraints and query plans. | Track backfill progress, lock waits, and replica lag. Verify the rollback or forward recovery path. |
| Concurrent writes, jobs, retries, or distributed state | Test controlled interleavings and failure recovery at the real boundary. Model-check critical invariants when event ordering can violate them. | Run a soak test for queue growth, duplicate effects, and stalled work. Trace retries and recovery. |
| Auth, permissions, tenancy, or untrusted input | Model threats and test denied paths with realistic roles. Use static analysis and defensive security tests in an authorised environment. | Audit access decisions and monitor errors or unexpected access patterns. |
| Performance, traffic, or infrastructure | Compare performance with the baseline under the same workload. Check resource budgets and configuration. | Run representative load or soak tests. Use canary thresholds and check telemetry before increasing traffic. |

For commands and checks by stage, read [Running the checks](references/running-checks.md). Run environment checks only where the task authorises them.

## Check an invariant

1. Name the invariant in the product's terms. For example, one idempotency key can commit at most one order.
2. Choose the method that can falsify it. Use property-based tests against the real implementation for broad input domains. Use TLA+ with TLC for interleavings and retry protocols. Use PlusCal if an algorithm with explicit process steps reads more clearly. Use Alloy for bounded relational questions such as membership and ownership. Prefer a proof tool when the claim needs all inputs or an unbounded guarantee.
3. Model the smallest system that keeps the relevant failure. Include the initial state, permitted transitions, and assumptions about the environment. Tie each atomic step to the actual transaction, lock, or message boundary. Make failures, retries, crashes, and duplicate delivery explicit where relevant.
4. Check safety as invariants. Check progress with a temporal property and state any fairness assumptions. Include a reachable success case. For Alloy, run a witness predicate to check that the facts admit a relevant instance before interpreting a successful assertion check.
5. Run the checker with named bounds and deliberate fault injection in a scratch copy. For example, remove the duplicate check and require the invariant to fail. Preserve the counterexample and replay the event sequence against the real entry point. Resolve any differences between the model and code before using the result.

Record the tested commit, tool versions, commands, results, and limits. Include seeds and shrink paths for generated tests. For model checking, include bounds, excluded behaviour, and the implementation paths behind model steps. A clean model run covers the stated model and scope. Mark timed-out, skipped, or unrun checks as such.

Use `/create-formal-verification-skill` when the project needs its own repeatable verification workflow.
