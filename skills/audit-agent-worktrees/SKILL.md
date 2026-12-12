---
name: audit-agent-worktrees
description: Use when auditing old agent worktrees or loose clones for unpushed work, active owners and safe removal.
---

# Audit agent worktrees

Agents leave many worktrees behind. Some hold the only copy of real work. This skill sorts each worktree or loose clone into **keep**, **ask** or **safe to delete**.

An audit only reads. Do not fetch, prune, push, write a backup or remove anything until a human approves that exact action. A request to audit is not approval.

Unlanded work is work that is not on the default branch and not on a pushed branch. Never delete unlanded work without a human's explicit approval for that worktree.

## 1. Make the inventory

For each repository, list every worktree:

```bash
git -C <repo> worktree list --porcelain
```

Also find loose clones and copies outside `git worktree list`, for example under the agent tool's worktree directory. Record for each one: path, branch, HEAD commit, last change time, size (`du -sh`), and whether it is a linked worktree or a loose clone.

Check for live processes with `lsof +D <path>` or the agent tool's own status command. A pool slot that looks unused is not proof that it is free.

Done when every worktree and clone has one inventory row.

## 2. Classify each row

Run these checks inside the worktree or clone. Write the evidence into the row.

Removing a linked worktree leaves its branches and stashes in the main repository. Removing a loose clone deletes every branch, tag and stash in it, so check all of them, not only the branch that is checked out. It also breaks any worktree linked to it, so each of those must be safe to delete first.

The parent's checks do not look inside submodules. If `git submodule status` lists any, run the loose-clone checks in each one too.

| Check | Command | Unlanded work if |
|---|---|---|
| Uncommitted changes | `git --no-optional-locks status --porcelain --untracked-files=all --ignored` | any line is not rebuildable output. An ignored `.env` or database file counts. |
| Stashes | `git stash list` | loose clone: any entry. Linked worktree: an entry for this branch. |
| Commits not on the remote, loose clone | `remote_refs=$(git ls-remote --heads --tags origin) \|\| exit 2; git log --oneline --ignore-missing --branches --tags --remotes HEAD --not $(printf '%s\n' "$remote_refs" \| cut -f1)` | the list is not empty |
| Tags not on the remote, loose clone | `remote_tags=$(git ls-remote --tags origin) \|\| exit 2; local_tags=$(git for-each-ref --format='%(objectname) %(refname)' refs/tags) \|\| exit 2; test -n "$local_tags" \|\| exit 0; printf '%s\n' "$local_tags" \| grep -vxFf <(printf '%s\n' "$remote_tags" \| tr '\t' ' ')` | the list is not empty |
| Commits not on the remote, linked worktree | the same command without `--branches --tags --remotes` | the list is not empty |
| Squash-merged | `gh pr list --state merged --head <branch>` | no merged PR includes the listed commits |
| Open PR | `gh pr list --state open --head <branch>` | an open PR exists: keep the worktree |

Run each remote check in its own shell. `git ls-remote` asks the remote for its refs now and changes nothing. If it fails, the command exits 2 and the row is **ask**. For the tag comparison, grep exit 1 means an empty list and passes. Any other nonzero exit is a failed check. Do not use `origin/<branch>` or `@{upstream}` as proof of a push: they are cached, and the remote branch can be gone.

A squash merge or rebase merge changes commit hashes, so the list can show commits that are already landed. If a merged PR exists for the branch, compare its final diff (`gh pr diff <number>`) with the branch (`git diff origin/<default>...<branch>`) before you call the work landed.

Sort each row. The first match wins:

1. **Keep**: an open PR, a live process, a locked worktree or recent activity.
2. **Ask**: any unlanded work, any check that failed or gave no clear answer, or a pool slot that its tool does not confirm as free. Show the human the branch, the commits and the diff summary.
3. **Safe to delete**: every check passed, every commit is on the remote or in a merged PR, and every tag is on the remote.

An audit ends here. Report the rows and what you want to remove.

## 3. Back up and delete, after approval

1. If a commit exists nowhere else, ask to push its branch: `git push origin <branch>`. If you cannot push, make a bundle: `git bundle create <backup-dir>/<branch>.bundle <branch>`. Run `git bundle verify <backup-dir>/<branch>.bundle` and confirm that it records a complete history before removal.
2. Remove only the approved rows. For a linked worktree, use `git -C <repo> worktree remove <path>`. If a tool manages the pool, leave removal and pruning to that tool. Move a loose clone to the Trash. Never use `--force` on a worktree that has unlanded work.
3. Record what you removed, the space it freed and every backup path.

Done when every row is deleted with evidence, kept with a reason, or waiting for a human answer.
