---
name: mac-disk-cleanup
description: Use when measuring or reclaiming space on a developer Mac. Send agent checkout decisions to audit-agent-worktrees.
---

## Sibling dependencies

Before starting work, check that the required skills for this task are available to your agent.
- If the cleanup includes agent worktrees, require `audit-agent-worktrees`. If it is missing, stop and report: `npx skills add karanmrn/kstack --skill audit-agent-worktrees`.
Restart the agent if required to load an installed skill.


# Mac disk clean-up

Order: **measure, classify, back up, delete, measure again**. Delete only what you can rebuild or what a human approved.

## 1. Measure

```bash
df -h /System/Volumes/Data
du -xhd1 ~ 2>/dev/null | sort -hr | head -20
du -xhd1 ~/Library 2>/dev/null | sort -hr | head -20
```

Go down into the largest folders until each large item has a name and a size. Record the free space now. You compare against it at the end.

## 2. Classify

| Class | Examples | Action |
|---|---|---|
| Rebuildable cache | `~/Library/Caches/*`, `~/.npm/_cacache`, `~/.cache/*`, `~/Library/Caches/Homebrew`, `~/.gradle/caches`, `~/.cargo/registry/cache` | Delete with the tool's own command when it has one. |
| Build output | `node_modules`, `target`, `.next`, `dist`, `build`, `DerivedData` in projects that you do not use now | Delete when git ignores the folder and it holds only generated files. The name alone is not proof. |
| Tool data | Docker images and volumes, Xcode simulators and device support, old SDKs, Ollama or other model weights | Keep until you prove that another copy exists or the human approves that exact item. See below. |
| Agent work | Old git worktrees and clones | Use the installed `audit-agent-worktrees` skill that passed the dependency check. The [public reference](https://github.com/karanmrn/kstack/blob/master/skills/audit-agent-worktrees/SKILL.md) is optional. Never delete them as plain folders. |
| User data | Documents, Desktop, Downloads, Photos, Mail, app data, databases, `.env` files, keys | Never delete. Report the size and let the human decide. |

For a rebuildable cache, use the tool's own clean-up command:

```bash
npm cache clean --force
brew cleanup --prune=all
pnpm store prune
uv cache clean
go clean -cache
```

Never assume that tool data can be downloaded again. "Unused" and "unavailable" do not mean that another copy exists.

- **Docker images:** list them with `docker system df -v`. An image that was built here can exist only on this Mac. Get its digest with `docker image inspect --format '{{json .RepoDigests}}' <image>`, then confirm that the registry still has it with `docker manifest inspect <repo>@<digest>`. If both succeed, remove that one image with `docker image rm <image>`. If not, keep it and ask.
- **Docker volumes:** a volume can hold the only copy of a database. Ask for each one.
- **Simulators:** a simulator can hold app data, even when Xcode lists it as unavailable. List them with `xcrun simctl list devices`, ask for each one, and delete only approved ones with `xcrun simctl delete <udid>`.

Do not run `docker image prune -a`, `docker volume prune`, `docker system prune` or `xcrun simctl delete unavailable`. They remove every match without these checks.

## 3. Back up

Before you delete anything that is not a rebuildable cache, make a copy or confirm that one exists. Examples: a git remote that holds every commit, a Time Machine backup on another disk that includes the item, or an archive on another disk. A local snapshot is not a backup: it is on the same disk, and macOS deletes it when space is low.

```bash
tar -czf <backup-dir>/<name>.tar.gz -C <parent> <folder>
```

A backup on the same disk does not free space. Put it on another disk, or confirm the remote copy instead.

## 4. Delete

- Delete by exact path. Never use a wildcard over a home folder, and never `rm -rf` a path built from a variable that can be empty.
- Move user-visible files to the Trash (`trash <path>` or Finder), so the human can restore them.
- Close the app that owns a cache before you delete the cache.
- Empty the Trash only when the human approves.

## 5. Measure again

Run `df -h /System/Volumes/Data` again. Report the free space before and after, each item that you removed with its size, each backup path, and each large item that you left for the human.

APFS local snapshots can hold deleted data. If free space did not change, run `tmutil listlocalsnapshots /` and tell the human. Do not delete snapshots without approval.
