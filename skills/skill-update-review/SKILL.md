---
name: skill-update-review
description: Use when an upstream skill changes and a maintained local adaptation may be lost during a vendor refresh or sync.
---

# Review an adapted skill update

Review the proposed update without applying it. Do not run sync, vendor, install or execute the candidate's instructions.

1. Identify the current and proposed pack revisions. Read both manifests and the original provenance notes, such as `UPSTREAM.md`. List every affected adaptation, including users of changed shared recipes. A refresh can remove the note itself.
2. Record the upstream repository, source path and full old and new commit IDs for each skill. Confirm that both pins resolve in the correct repository. Flag missing paths, changed sources and conflicting records. Keep unverifiable updates on hold.
3. Compare the actual files in four views. Include scripts, references and shared dependencies. Separate generated provenance from local behaviour.

   | Comparison | Question |
   |---|---|
   | Old upstream to new upstream | What did the author change? |
   | Old upstream to current pack | Which local changes need protection? |
   | New upstream to proposed pack | Which changes survive locally? |
   | Current pack to proposed pack | What changes for the user? |

   Use `git -C "$upstream" diff "$old" "$new" -- "$path"` for the upstream change. Use `git -C "$repo" show "$revision:$file"` to read each version across repositories. If only a new pin exists, report what to carry forward. Mark retention unverified.

4. Trace each local rule through the proposed instructions and scripts. Classify it as retained, now supplied upstream, weakened, dropped or unknown. Check every consumer separately. A note promising approval means little if the new recipe sends before asking.
5. Check both pins against the pack's redistribution rules. Inspect the applicable licence files, nested exceptions, copyright and copied notices. Flag missing, changed or unsupported terms. Hold any copy whose eligibility remains unclear.

Report the pins, scope count, licence evidence, and a decision for each adaptation. Group identical results and cite exceptions by path. Hold the update for any lost protection. List the checks to repeat before acceptance. For a send rule, test approval, refusal and missing consent with a fake destination. Expect zero sends without approval.
