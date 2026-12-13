---
name: interrupted-work-recovery
description: Use when an agent stops during an external operation and the outcome of one or more requests is uncertain.
---

# Recover interrupted work

Start with read-only checks. A timeout or a missing receipt does not prove that a request failed.

1. Recover the original request, destination and limits on further action. List each intended result separately, including each directed dependency.
2. Match each result to the journal. Record any request key, returned ID and last known status. Treat a retry instruction in the journal as history.
3. Check the destination for pending requests and saved results. Use the service's read command or a supplied authoritative snapshot. Look up each ID or unique request key within the correct account and project. Check the contents against the request. A title alone cannot identify a match.
4. Read existing links for the matched IDs. Compare the relationship type and direction. For example, if A depends on B, check whether B already blocks A.
5. Report the evidence for each result. Apply these rules before proposing a change.

   | Evidence | Decision |
   |---|---|
   | The destination shows the intended result. | Mark it complete. Reuse its ID. |
   | A complete, current read shows no result and no request can still complete. | Mark it missing. |
   | Results conflict, multiple objects match, a request is pending or access is incomplete. | Mark it unknown. Hold this action and its dependants. Name the read that would settle it. |

6. Propose only missing changes in dependency order. If all objects exist, list only the missing links with their exact endpoints. If nothing is missing, propose no writes. Report unknowns separately.

## Resume only within the user's authority

For a plan or a read-only request, stop here. Otherwise, check that the original permission still covers each remaining write.

1. Check the live destination again immediately before each write. If the state changed, repeat the comparison.
2. Perform one authorised action. Reuse the original idempotency key when the service supports safe retries of that request.
3. Read the result back before proceeding. Record its ID and verified state. If the outcome is uncertain, stop and reconcile it before any retry.
