---
name: review-evidence-reconciliation
description: Use when reviewers disagree about a finding or cite different revisions of the same change.
---

# Reconcile review evidence

Use the existing reviews and their supporting records. Do not launch another review, change the code or resolve threads.

1. Identify the target revision from the request or the current change record. For a local target, run `git rev-parse HEAD` and `git status --short`. Record any local changes separately.
2. Group claims by the behaviour and conditions under dispute. Separate different inputs or environments when both claims could be true.
3. Read the cited logs, diffs or reproductions. For each reviewer, record the exact revision examined, the check, the expected result and the observation. Cite the source. A review timestamp cannot identify the tested revision.
4. Compare each record with the target. Mark evidence for another revision **stale**. Mark the match **unknown** if either revision or the relevant local changes cannot be established.
5. Decide each finding from the matching evidence. Keep a reproduced failure **open**, even after a later approval. If current runs conflict, retain both results and flag the disagreement. If evidence is missing, leave the finding **unresolved**. Mark a claim **refuted** only if current evidence rules it out under the reported conditions.
6. If the target moved, repeat the comparison against the new revision.

Return one table with one row per disputed claim. Include the smallest check that would settle each open question.

| Claim and target | Reviewers and tested revisions | Competing evidence | Finding and next check |
|---|---|---|---|
| Export preserves accents on v4 | Lee tested v3. Jo tested v4. | Lee's approval is stale. Log 7 preserved `café`. Log 9 on v4 produced `caf?`. | Open. Repeat the UTF-8 export with the same input after the fix. |
