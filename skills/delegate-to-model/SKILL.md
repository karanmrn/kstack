---
name: delegate-to-model
description: Use when requesting a second opinion or handing one bounded task to another authorised model and checking its result.
---

# Delegate to another model

You own the task. Check the worker's result before you use it.

## 1. Choose the worker

| Need | Worker |
|---|---|
| Code change, investigation or review | Codex CLI |
| Coding model available through Cursor | Cursor agent CLI |
| One answer, review or rewrite without file access | OpenRouter |

Match the model and reasoning effort to the risk and difficulty. Check availability and quota. If quota runs out, preserve the context and checkout. Switch only to an authorised provider and report the change. Check `<cli> --help` if a flag fails.

## 2. Write the handoff

Use one authorised, isolated checkout for the selected writer. Set `repo` to its absolute path. Use absolute paths outside the checkout for the handoff, result, events, follow-up and inventories (`before` and `after`). Record the starting commit and status before dispatch.

```bash
base=$(git -C "$repo" rev-parse HEAD)
git -C "$repo" status --short --ignored --untracked-files=all > "$before"
```

Capture content hashes for untracked and ignored files before dispatch. Keep the inventory private because hashes can reveal low-entropy secrets. Use separate paths for `before_hashes` and `after_hashes` outside the checkout. Run this function in the same shell before and after the worker runs.

```bash
inventory_files() {
  python3 - "$repo" "$1" <<'PYTHON'
import hashlib
import json
import os
import subprocess
import sys

repo, output = sys.argv[1:]
paths = set()
for flags in ([], ["--ignored"]):
    result = subprocess.check_output(
        ["git", "-C", repo, "ls-files", "--others", "--exclude-standard", "-z", *flags]
    )
    paths.update(os.fsdecode(path) for path in result.split(b"\0") if path)

inventory = {}
for path in sorted(paths):
    full = os.path.join(repo, path)
    if os.path.islink(full):
        data = os.fsencode(os.readlink(full))
        kind = "symlink"
    else:
        with open(full, "rb") as source:
            data = source.read()
        kind = "file"
    inventory[path] = [kind, hashlib.sha256(data).hexdigest()]
with open(output, "w", encoding="utf-8") as target:
    json.dump(inventory, target, ensure_ascii=True, sort_keys=True)
PYTHON
}
inventory_files "$before_hashes"
```

Write the goal, scope, relevant files and prior findings to `$handoff` immediately before dispatch. Do not edit it after the worker starts. Specify permissions, acceptance checks and the report format. Exclude secrets and private data. Forbid commits, pushes and new dependencies unless authorised.

## 3. Run one worker

### Codex

Use `read-only` for analysis. Use `workspace-write` only for authorised edits.

```bash
codex exec -C "$repo" -s read-only -m "$model" --json -o "$result" - < "$handoff" > "$events"
```

Record `thread_id` from the `thread.started` event in `$events`. For a review, run `codex exec -C "$repo" review --uncommitted` for pending changes or use `--base "$base"` for commits.

### Cursor

For authorised edits, omit `--mode plan`. Record the chat ID for follow-up.

```bash
cursor-agent --list-models
chat_id=$(cursor-agent create-chat)
[ -n "$chat_id" ] || { echo "No Cursor chat ID" >&2; exit 1; }
cursor-agent -p --resume "$chat_id" --mode plan --workspace "$repo" --model "$model" \
  --output-format text "$(cat "$handoff")" > "$result"
```

### OpenRouter

Set `skills` to the absolute parent of this skill's directory. Use only the sibling [OpenRouter script](../openrouter/scripts/openrouter). Never search PATH. Stop if the script is missing or its help lacks `--max-tokens`.

```bash
router="$skills/openrouter/scripts/openrouter"
"$router" ask --help
"$router" list "$model"
```

Check all charges. Confirm permission to send the handoff and spend credit. Set a positive reply limit. It does not cap input charges or fees.

```bash
"$router" ask "$model" - --max-tokens "$limit" < "$handoff" > "$result"
```

OpenCode starts a coding agent. Check its tools, workspace and permissions before sending a handoff.

## 4. Check the result

1. Wait for the worker to exit. Check its exit status and read the full result.
2. Compare the checkout with the starting state. Read each changed source file. Report changed ignored files by path. Do not print contents that may contain secrets.

   ```bash
   git -C "$repo" status --short --ignored --untracked-files=all > "$after"
   diff -u "$before" "$after"
   git -C "$repo" diff "$base" HEAD
   git -C "$repo" diff --cached
   git -C "$repo" diff
   inventory_files "$after_hashes"
   python3 - "$before_hashes" "$after_hashes" <<'PYTHON'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as source:
    before = json.load(source)
with open(sys.argv[2], encoding="utf-8") as source:
    after = json.load(source)
for path in sorted(before.keys() | after.keys()):
    if before.get(path) != after.get(path):
        print(repr(path))
PYTHON
   ```

3. Delete the private hash inventories after the review. Check scope, test changes, claims and file references. Run the acceptance checks, tests and lint yourself.
4. Accept only verified changes. Report the model, its work and your checks.

On failure, send one focused follow-up with the failure output. Resume only the recorded session. If the ID is missing, stop and identify the session first.

```bash
codex exec resume "$thread_id" - < "$followup"
```

For Cursor, use `cursor-agent -p --resume "$chat_id" --workspace "$repo" "$(cat "$followup")"`. After two failed rounds, do the task yourself or choose another authorised worker.
