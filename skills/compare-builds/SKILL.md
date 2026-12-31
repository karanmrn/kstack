---
name: compare-builds
description: Use when two independent implementations need the same acceptance check and blind review of both patches before selection.
---

# Compare independent builds

This is the coordinator's procedure. A blind participant uses only its assigned packet. Keep private files outside the repository. Do not put names, findings, votes or packet paths on a shared board.

1. Confirm authority to delegate and the ability to isolate sessions. Use two builders and two separate reviewers. Prefer four distinct models. If isolation or independent roles are unavailable, report the gap. Never simulate a second opinion.
2. From the common base, check `kstack-check split --help` and `kstack-check compare --help`. Write a neutral brief with four nonempty lines beginning `Goal:`, `Principle:`, `Evidence:` and `Check:`. Exclude identities, commit IDs and earlier conclusions.
3. Run the following command with the real identities. Save the task ID and exact base privately. The command prepares packets. It does not launch workers.

   ```sh
   kstack-check split --brief "$brief" --builders "$builder1" "$builder2" --reviewers "$reviewer1" "$reviewer2"
   ```

4. Give each builder its own packet and an isolated copy of that base. Set `KSTACK_BLIND=1` for each participant. Withhold the board, shared history, other work and scores. Collect the changes privately. Confirm that the two tips have the frozen merge base. Run the same acceptance check on both.
5. Run `kstack-check compare "$task" "$left" "$right"`. Inspect both packets for disclosures. Before handoff, include the following text as `answer-format.txt` in each packet. Leave the generated files intact.

   ```text
   Return only one JSON object with keys "A" and "B". Each value must be an object with a "verdict" of "approve", "changes" or "inconclusive" and a nonempty "evidence" string. For "changes", include a "reproduce" string with concrete steps in that same object.
   ```

6. Give each fresh reviewer only their packet, including both anonymous patches and the answer format. Do not infer which tip is A from argument order. Reproduce a reported defect before acting on it. Never turn an inconclusive result into approval.
7. In the checkout printed by compare, run `kstack-check --base "$base" vote "$reviewer" < "$answer"` once per reviewer. From each candidate checkout run `kstack-check --base "$base" ready`. Check project requirements separately.
8. Only a candidate with both approvals can win. If both qualify, use the frozen measure and report a tie honestly. If neither qualifies, compare revisions once more under the same task ID. An unchanged commit keeps its first-round votes. Stop after two rounds. Report remaining blockers privately. Selection does not authorise publication.
