---
name: land-batch
description: Use when checking one to three proposed changes together before merge, isolating a failing batch or verifying release evidence for an exact commit. Default to preflight.
---

# Check a landing batch

If you are a blind participant (`KSTACK_BLIND=1`), skip this workflow. Use only the assigned packet and any supplied isolated build inputs. A builder runs its acceptance check. A reviewer assesses the supplied change. Return the requested result privately and stop. Do not consult guides, the board, history, other answers or scores. Do not run `kstack-check` or start other agents.

Only the landing coordinator runs this procedure. Default to preflight. Keep the project's required pull requests, merge queue and approvals. A passing batch grants no permission to publish.

Before any handoff, check authority to delegate, share the inputs and isolate each job or session. Automatic selection grants none of these permissions. If a prerequisite is missing, do not assign work or send a checkout or packet. Complete only permitted local checks and report missing evidence. Keep platform jobs separate from blind reviews.

1. Read the target project's release rules. Fetch the destination branch. Check `kstack-check land --help` and `kstack-check platform --help`. If either command is missing, report the missing capability. Do not substitute an unchecked push.
2. Queue at most three independent tips. For a stack, supply only the top. Run `kstack-check land "$first" "$second"` with the actual tips. Save the printed commit and target. A request for checks means evidence is pending.
3. Require two native platforms by default, Linux and macOS. Add Windows if the owner or project requires it, the checker requests it, or the change affects Windows-specific behaviour. Check the actual diff for Windows paths, process handling, installation or CI changes, even in shared code. Include `--require-windows` on every `land` command in those cases, including splits and publication. The Git setting `kstack.requireWindows` enforces a standing project requirement when true. Otherwise proceed without a Windows report or waiver.

   Use a fresh checkout of that exact commit on each required, trusted runner. Respect local-only scope. Run the project's real checks there. Record a unique job reference and a new result file outside the checkout. This example assumes the project uses Python test discovery.

   ```sh
   kstack-check platform --out "$report" --run "$job_url" -- python3 -m unittest discover -s tests
   ```

4. Collect the native reports, including failures. Verify their provenance. Never use a report supplied by a candidate, relabel an OS or reuse a parent commit's results. Repeat preflight with one `--checks` option per report. A supplied Windows failure blocks the batch even when Windows was optional.

   ```sh
   kstack-check land "$first" "$second" --checks "$linux" --checks "$macos"
   ```

   When Windows applies, add `--require-windows --checks "$windows"`. If a Windows job fails, test both halves on Windows too.

5. For a failed batch, test the printed halves and add the reports to the next preflight. Report each isolated failure to the coordinator. Only return it to its builder through an authorised handoff. If both halves pass separately, investigate the interaction. Retest the combined survivors before queuing them again.
6. Check the reviews and project gates for every proposal. A combined commit needs its own checkout, independent reviews and `kstack-check ready`. Use `kstack-check plan` in that checkout to list required evidence. Do not publish with missing evidence. If the target moves or the queue creates a new commit, check that revision again.

   For new reviews, first confirm delegation authority, isolation and two independent reviewers. Without all three, skip assignments and report the gap. For an authorised review, inspect each generated `task.txt` before handoff. It must limit inputs to the assigned packet, forbid board and checker access, require one JSON object with `verdict`, nonempty `evidence` and, for `changes`, nonempty `reproduce` steps, and say “Stop after the private handoff.” If anything is missing, withhold the packet, report the gap and finish only permitted local checks. Never modify a packet. Set `KSTACK_BLIND=1` before launching each fresh reviewer without guides, history, automatic imports or shared tools. Give each only their own packet. Record private answers with `kstack-check vote`.

7. Report exactly which commit passed, failed or lacks evidence. Stop for a preflight request. Only when the owner explicitly authorises a direct update and the project permits it, repeat the successful command with `--push`. Never disable hooks, force an update or deploy as part of this skill.
