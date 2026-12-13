---
name: delivery-verification
description: Use when verifying that a tested change matches the revision merged or deployed, including after integration changes.
---

# Delivery verification

Requires: `working-agreement` and `pr-proof-images`. Before starting, locate both installed skills. If either is missing, stop and name each skill to install.

Use the [working agreement's delivery evidence](../working-agreement/SKILL.md#record-delivery-evidence) for the evidence format and release boundaries. This procedure checks each revision separately. It does not authorise a merge or deployment.

## 1. Identify the change

1. Record the original request and its acceptance criteria. Record the comparison base as a full commit ID.
2. Compare the base with the proposed revision. Include generated files and integration changes in the review.
3. Record the proposed revision and the checks needed for the request. Record missing criteria or evidence as unknown.

## 2. Capture and test the source

1. Run the following commands in the repository immediately before the checks. Record their complete output with the results.

   ```sh
   set -e
   git rev-parse HEAD
   git status --porcelain=v1 --untracked-files=all --ignore-submodules=none
   git submodule status --recursive
   git submodule foreach --recursive 'git rev-parse HEAD && git status --porcelain=v1 --untracked-files=all --ignore-submodules=none'
   ```

2. Record the tested commit and every dirty path, including staged, unstaged and untracked files. Record `clean` when there are none. Record every submodule path and checked-out commit recursively, regardless of its ignore configuration. If any submodule is uninitialised or its capture fails, report the tested source as unknown.
3. Preserve the staged and working-tree contents of every dirty path with the proof. Include untracked files, file types, modes, symlink targets, and deletions. If preservation is unavailable, report the tested source as unknown. Do not publish secrets.
4. Identify all ignored files and other inputs used by the build and checks. Preserve their contents and metadata with the proof. If you cannot identify or preserve every relevant input, report the tested source as unknown. Do not publish secrets.
5. For each check, establish the actual source and inputs it uses. Use an immutable source and inputs, or preserve evidence of the contents used throughout the check. Before-and-after captures alone do not prove this. If neither method is available, report that check's tested source as unknown.
6. Run the relevant checks. Record each command, outcome, proof artefact, and evidence of the source and inputs used. Record unavailable checks as unknown.
7. Repeat the complete capture after testing, including every submodule. Compare all preserved contents and metadata, even when status is unchanged. If either capture is incomplete, report the tested source as unknown. If source or inputs changed during testing, identify the affected checks and repeat them on the final source.
8. For visible changes, use [PR proof images](../pr-proof-images/SKILL.md). Check hosted images load as that skill specifies.

## 3. Check integration and delivery

1. Record the CI result, the revision CI tested, and a link to its output. If no CI exists, say so and record the local checks separately.
2. Read the merge result from the forge. Record the merged commit separately from the tested commit. If not merged, record `not merged`.
3. Compare each check's actual tested source, including submodule commits, preserved dirty contents and metadata, with the merged revision and its recursive submodule revisions. Account for squash, rebase, merge commits, and changes from other branches. Apply the same source and input evidence requirements to integrated checks. Compare relevant ignored and other inputs with those used for integrated checks. If any required comparison cannot be made, report it as unknown.
4. If the source differs, including a generated catalogue, mark affected proof stale. Run the affected checks on the integrated revision and replace the stale proof.
5. Compare the CI-tested revision with the merged commit. Mark CI proof stale if the revisions differ. If either revision is unknown, report CI proof as unknown. Run CI on the merged commit to replace stale proof.
6. Read the deployed revision from the deployment provider or another authoritative source. Record it and the live URL separately. If unavailable, record `unknown`. A merge alone does not establish a deployment.
7. Compare the deployed build's source revision, recursive submodule revisions, build identity, and relevant inputs with each check's actual tested source and relevant CI proof. A mismatched or unknown build invalidates the deployment claim. Obtain matching proof or report the gap.
8. Recheck these comparisons after any change. Report each stage independently as verified, stale, unknown, or not applicable. Report CI as verified only when its result passed and its tested revision matches the merged commit. Do not call the delivery verified while required proof is stale or unknown.
