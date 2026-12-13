---
name: ci-failure-attribution
description: Use when a CI check fails and you need to determine whether the change caused the failure.
---

# CI failure attribution

Use this alongside `babysit-pr` for PR checks and `diagnosing-bugs` for root-cause investigation. Follow the project's pipeline rules.

1. Record the failed check, annotations, failure signature, run link, and exact change and base commits. Separate queue time from execution time.
2. Run the same check on each commit in isolated environments. Match the runner, command, dependencies, data, configuration, and environment as closely as possible. Record differences. Preserve the original thresholds. Set each process working directory to its own isolated copy. Executing paths from a shared working directory does not count. If isolated runs are unavailable, report the attribution as unknown.
3. Compare the same failure signature on both commits. An equivalent failure on both supports an inherited failure. A repeatable failure on the change with a passing base supports a change-caused failure. Never call a failure pre-existing without running the base.
4. If results vary, repeat equivalent runs on both commits, preferably in alternating order. Record each result and sample count. An intermittent result supports flakiness but does not rule out a change-caused regression.
5. Investigate each distinct failure separately. If a proven runner or environment difference caused it, classify it as environmental. Otherwise, classify it as unknown when runs cannot be compared, the base cannot run, or evidence conflicts.
6. Report the commits, commands, environments, failure signatures, results, evidence links, and remaining uncertainty. Do not waive or bypass a required check because a failure appears inherited or flaky. End each failure report with exactly one attribution: new, inherited, environmental, or unknown, and the supporting evidence.
