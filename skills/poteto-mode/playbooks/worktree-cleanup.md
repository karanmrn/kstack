### Worktree and simulator cleanup

1. Record `df -h /`. Run `scripts/worktree-audit.sh [-b <pr-base-ref>] [repo-path]` to inventory linked worktrees.
2. Treat every bucket as a review item. The helper cannot prove ownership, publication, backup completeness, or pool availability.
3. Use `audit-agent-worktrees` to inspect ignored and untracked files, commits, stashes, submodules, live activity, and remote state.
4. Confirm the owning tool has released each managed pool slot. Unknown ownership or unsupported state stays on hold.
5. Verify a complete backup of local-only state and confirm publication with live remote evidence. Hold any unreadable or unpublished state for review.
6. Obtain explicit approval for each removal. Use the owning tool for managed slots. Do not force removal or delete ignored files without specific approval.
7. Record the approved actions, backup evidence, and `df -h /` after removal.

8. Simulators and other reclaimers. Simulators are usually the next-biggest win. `xcrun simctl --set testing delete all` (XCTestDevices clones), `xcrun simctl delete unavailable`, and `xcrun simctl runtime list` then `runtime delete <id>` for old runtimes. More when needed: Xcode `DerivedData` and `iOS DeviceSupport`, `~/Library/Application Support/Cursor` (`state.vscdb.backup`, and `snapshots/roots/<root>` where a `<root>` named for a folder you opened as a workspace balloons), package caches (pnpm, uv, brew, yarn). Clear only caches the user has not said to keep.
