---
name: flaky-test-investigation
description: Use when a test fails intermittently or its result changes between runs or environments.
---

# Flaky test investigation

1. Capture the failure signature, test command, revision, original threshold and environment. Include runner, dependencies, worker count and relevant load.
2. Reproduce the failure before changing code. Record the sample count, failures and distinct signatures for each run condition.
3. Run the test alone and under normal concurrency. Use repeated samples and record both passes and failures.
4. Compare the change with the same baseline under equivalent conditions. Alternate runs when possible and record differences that prevent comparison.
5. Investigate contention, shared state and cleanup. Change one suspected cause at a time and repeat both conditions against the baseline.
6. Report failure counts, sample counts, conditions, evidence and remaining uncertainty. Keep separate failures visible, including deterministic regressions.

Keep the original threshold. Never weaken or skip a test, or retry until green, to make it pass. A passing rerun does not prove a fix. If the evidence cannot establish a cause or a fair comparison, report the result as unknown.
