---
name: integration-rehearsal
description: Use when two or more changes pass separately and you need to check them together before merge.
---

# Rehearse an integration

Keep the source checkout and its refs unchanged. Do not publish, merge into a shared branch or claim delivery.

1. Confirm the target and the proposed inputs. Record their full commit IDs. Check which change defines data or behaviour that another consumes. Put the producer first unless the request specifies an order.
2. Compare each input with the base. Map shared paths and dependencies across files. Write down what must survive from each input before running the checks.
3. Use a trusted checkout with `scripts/check-integration.py` and the intended base at local `master`. The script runs candidate code and can install test dependencies. Check permissions first. If the runner, base or permissions are missing, report the gap. Never move `master` to make the check run.
4. Run the checker from the repository root. Replace the example refs with the ordered inputs. Numeric arguments fetch pull request heads from `origin`. Use local commits for offline checks.

   ```sh
   git rev-parse --verify 'master^{commit}'
   python3 scripts/check-integration.py catalogue routing
   ```

5. Match the printed base and inputs to the requested commits. Record the exit status, versions, combined commit, tests, skips, render and freshness. On a merge failure, list the failing input and unmerged paths. Mark later checks as unrun. Repeat with resolved inputs when available.
6. Test the combined behaviour against the expectations from step 2, even after a clean merge and fresh render. The checker removes its clone. If needed, replay the printed commits in order in a separate disposable clone. Use the checker's merge flags, identity and dates. Verify that the replay produces the printed combined commit. Label any other replay as separate evidence. Never resolve conflicts in the source checkout.

For example, compare each optional skill's primary and additional families with its generated routing row. One destination shared by two families must list both. A renderer can reproduce its own omission on every run.

Report the order and reason, conflicts by path, expected and observed behaviour, and check results. Block on any lost behaviour. Mark missing proof unknown. Repeat the rehearsal if the base, inputs or order change.
