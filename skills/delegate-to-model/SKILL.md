---
name: delegate-to-model
description: Use when requesting a second opinion or handing one bounded task to another authorised model and checking its result.
---

## Sibling dependencies

Before starting work, check that the required skills for this task are available to your agent.
- If the task uses OpenRouter, resolve the installed `openrouter` skill and check that its `scripts/openrouter` is executable. If it is missing or not executable, stop and report: `npx skills add karanmrn/kstack --skill openrouter`.
Restart the agent if required to load an installed skill.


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

Use one authorised, isolated checkout for the selected writer. Set `repo` to its absolute path. Use absolute paths outside the checkout for the handoff, result, events, follow-up and starting status (`before`). Record the starting commit and status before dispatch.

```bash
starting_head=$(git -C "$repo" rev-parse HEAD)
git -C "$repo" status --short --ignored --untracked-files=all > "$before"
```

Write the goal, scope, relevant files and prior findings to `$handoff` immediately before dispatch. Do not edit it after the worker starts. Specify permissions, acceptance checks and the report format. Exclude secrets and private data. Forbid commits, pushes and new dependencies unless authorised.

## 3. Run one worker

### Codex

Use `read-only` for analysis. Use `workspace-write` only for authorised edits.

```bash
codex exec -C "$repo" -s read-only -m "$model" --json -o "$result" - < "$handoff" > "$events"
```

Record `thread_id` from the `thread.started` event in `$events`. For pending changes, run `codex exec -C "$repo" review --uncommitted`. For committed changes, resolve this skill's installed directory as `skill_dir`. Run `"$skill_dir/scripts/review-commits" "$repo" "$target_ref"` with the target branch or an explicit earlier commit. Check that the displayed diff covers the intended changes before typing `yes` to start the review. The command stops on an empty diff or if HEAD changes after the preview. Keep `starting_head` for detecting worker commits.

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

Set `router` to the absolute path of `scripts/openrouter` in the installed `openrouter` skill that passed the dependency check. The [public reference](https://github.com/karanmrn/kstack/blob/master/skills/openrouter/scripts/openrouter) is optional. Never search PATH. Stop if the script is missing or its help lacks `--max-tokens`.

```bash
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
   git -C "$repo" status --short --ignored --untracked-files=all | diff -u "$before" -
   git -C "$repo" diff "$starting_head" HEAD
   git -C "$repo" diff --cached
   git -C "$repo" diff
   find "$repo" -type f \( -newer "$handoff" -o -cnewer "$handoff" \) -not -path "*/.git/*"
   ```

3. Check scope, test changes, claims and file references. Run the acceptance checks, tests and lint yourself.
4. Accept only verified changes. Report the model, its work and your checks.

On failure, send one focused follow-up with the failure output. Resume only the recorded session. If the ID is missing, stop and identify the session first.

```bash
codex exec resume "$thread_id" - < "$followup"
```

For Cursor, use `cursor-agent -p --resume "$chat_id" --workspace "$repo" "$(cat "$followup")"`. After two failed rounds, do the task yourself or choose another authorised worker.
