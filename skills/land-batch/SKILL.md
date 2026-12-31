---
name: land-batch
description: Use when checking one to three proposed changes together before merge, isolating a failing batch or verifying release evidence for an exact commit. Default to preflight.
---

# Check a landing batch

If you are a blind participant (`KSTACK_BLIND=1`), skip this workflow. Use only the assigned packet and any supplied isolated build inputs. A builder runs its acceptance check. A reviewer assesses the supplied change. Return the requested result privately and stop. Do not consult guides, the board, history, other answers or scores. Do not run `kstack-check` or start other agents.

Only the landing coordinator runs this procedure. Default to preflight. Keep the project's required pull requests, merge queue and approvals. A passing batch grants no permission to publish.

1. Read the target project's release rules. Fetch the destination branch. Check `kstack-check land --help` and `kstack-check platform --help`. If either command is missing, report the missing capability. Do not substitute an unchecked push.
2. Queue at most three independent tips. For a stack, supply only the top. Run `kstack-check land "$first" "$second"` with the actual tips. Save the printed commit and target. A request for checks means evidence is pending.
3. Give a fresh checkout of that exact commit to trusted Linux, macOS and Windows runners. Run each project's real checks there. Record a unique job reference and a new result file outside the checkout. This example assumes the project uses Python test discovery.

   ```sh
   kstack-check platform --out "$report" --run "$job_url" -- python3 -m unittest discover -s tests
   ```

4. Collect the native reports, including failures. Verify their provenance. Never use a report supplied by a candidate, relabel an OS or reuse a parent commit's results. Repeat preflight with one `--checks` option per report.

   ```sh
   kstack-check land "$first" "$second" --checks "$linux" --checks "$macos" --checks "$windows"
   ```

5. For a failed batch, test the printed halves and add the reports to the next preflight. Return isolated failures to their builders. If both halves pass separately, investigate the interaction. Retest the combined survivors before queuing them again.
6. Check the reviews and project gates for every proposal. A combined commit needs its own checkout, independent reviews and `kstack-check ready`. Use `kstack-check plan` in that checkout to list required evidence. Before assigning reviews, confirm permission to delegate and the ability to isolate independent reviewers. If either is missing, skip delegation, finish the permitted checks and report the gap. Do not publish with missing evidence. If the target moves or the queue creates a new commit, check that revision again.
7. Report exactly which commit passed, failed or lacks evidence. Stop for a preflight request. Only when the owner explicitly authorises a direct update and the project permits it, repeat the successful command with `--push`. Never disable hooks, force an update or deploy as part of this skill.
