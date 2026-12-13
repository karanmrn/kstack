---
name: ci-failure-attribution
description: Use when a CI check fails and you need to determine whether the change caused the failure.
---

# CI failure attribution

Use this alongside `babysit-pr` for PR checks and `diagnosing-bugs` for root-cause investigation. Follow the project's pipeline rules.

1. Record the failed check, annotations, failure signature, run link, and exact change and base commits. Separate queue time from execution time.
2. Run the same check on each commit in isolated environments. Match the runner, command, dependencies, data, configuration, and environment as closely as possible. Record differences. Preserve the original thresholds.
3. Compare the same failure signature on both commits. An equivalent failure on both supports an inherited failure. A repeatable failure on the change with a passing base supports a change-caused failure. Never call a failure pre-existing without running the base.
4. If results vary, repeat equivalent runs on both commits, preferably in alternating order. Record each result and sample count. An intermittent result supports flakiness but does not rule out a change-caused regression.
5. If runs cannot be compared, the base cannot run, or evidence conflicts, report attribution as unknown. An environment mismatch can explain a difference only with evidence. Investigate each distinct failure separately.
6. Report the commits, commands, environments, failure signatures, results, evidence links, and remaining uncertainty. Do not waive or bypass a required check because a failure appears inherited or flaky.
