### Worktree and simulator cleanup

1. Record `df -h /`. Run `scripts/worktree-audit.sh [-b <pr-base-ref>] [repo-path]` to inventory linked worktrees. The helper defaults to offline. Use `--remote` only when the task permits remote fetch and PR lookup. Offline PR state is unknown.
2. Treat every bucket as a review item. The helper cannot prove ownership, publication, backup completeness, or pool availability.
3. Use `audit-agent-worktrees` to inspect ignored and untracked files, commits, stashes, submodules, live activity, and remote state.
4. Confirm the owning tool has released each managed pool slot. Unknown ownership or unsupported state stays on hold.
5. Verify a complete backup of local-only state and confirm publication with live remote evidence. Hold any unreadable or unpublished state for review.
6. Obtain explicit approval for each removal. Use the owning tool for managed slots. Do not force removal or delete ignored files without specific approval.
7. Record the approved actions, backup evidence, and `df -h /` after removal.

8. For simulators, runtimes, device support and other storage, use the installed `mac-disk-cleanup` skill. If it is unavailable, stop and report the missing skill. List simulators individually and retain each until its exact removal is approved. Never bulk-delete unavailable devices or testing clones. Follow the Mac guidance for backup and other tool data.
