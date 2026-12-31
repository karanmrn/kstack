---
name: compare-builds
description: Use when comparing two viable implementations from the same base or arranging blind review of competing patches. Start before either builder works.
---

# Compare independent builds

If you are a blind participant (`KSTACK_BLIND=1`), skip this workflow. Use only the assigned packet and any supplied isolated build inputs. A builder runs its acceptance check. A reviewer assesses the supplied change. Return the requested result privately and stop. Do not consult guides, the board, history, other answers or scores. Do not run `kstack-check` or start other agents.

Only the coordinator follows the remaining steps. Keep private files outside the repository. Do not put names, findings, votes or packet paths on a shared board.

Before giving **any** packet to a builder or reviewer, inspect its generated `task.txt`. It must limit work to the assigned inputs, forbid board and checker access, and say “Stop after the private handoff.” If any requirement is missing, withhold the packet, report the outdated client and finish only permitted local checks. Never edit the packet. Set `KSTACK_BLIND=1` before launching each fresh isolated session without startup guides, automatic imports, history or shared tools.

1. Confirm authority to delegate and the ability to isolate sessions. Use two builders and two separate reviewers. Prefer four distinct models. If permission, isolation or independent roles are missing, stop before preparing or handing out packets. Run only permitted local checks. For existing commits, use `kstack-check plan` in each checkout to list required evidence. Report what is missing. Never simulate a second opinion.
2. From the common base, check `kstack-check split --help` and `kstack-check compare --help`. Use `kstack-check brief` to print the shared template. Complete each field once outside the checkout. Use `Goal` for the user outcome, `Principle` for the project rule, `Evidence` for the observed problem, `Simplicity` for what to remove or reuse, `Experiment` for the smallest comparison and `Check` for the pass condition. Exclude identities, commit IDs and earlier conclusions. For a file named task.txt, run `kstack-check brief task.txt` before assigning work. Give both builders the same constraints without prescribing a solution.
3. Run the following command with the real identities. Save the task ID and exact base privately. The command prepares packets. It does not launch workers.

   ```sh
   kstack-check split --brief "$brief" --builders "$builder1" "$builder2" --reviewers "$reviewer1" "$reviewer2"
   ```

4. Give each builder its own packet and an isolated copy of that base. Withhold the board, shared history, other work and scores. Collect the changes privately. Confirm that the two tips have the frozen merge base. Run the same acceptance check on both.
5. Run `kstack-check compare "$task" "$left" "$right"`. Inspect both packets for disclosures. Check that each `task.txt` requests JSON keyed by `A` and `B`. Each value must have `verdict`, nonempty `evidence` and, for `changes`, nonempty `reproduce` steps. If the format is missing, stop the review, report the outdated client and finish only permitted local checks. Leave the packets intact.
6. Give each fresh reviewer only their packet, including both anonymous patches. Do not infer which tip is A from argument order. Reproduce a reported defect before acting on it. Never turn an inconclusive result into approval.
7. In the checkout printed by compare, run `kstack-check --base "$base" vote "$reviewer" < "$answer"` once per reviewer. From each candidate checkout run `kstack-check --base "$base" ready`. Check project requirements separately.
8. Only a candidate with both approvals can win. If both qualify, use the frozen measure and report a tie honestly. If neither qualifies, compare revisions once more under the same task ID. An unchanged commit keeps its first-round votes. Stop after two rounds. Report remaining blockers privately. Selection does not authorise publication.
