---
name: openrouter
description: Use when the user names OpenRouter or asks to list, price, compare or launch models through its API.
license: MIT
---

# OpenRouter

Set `router` to `scripts/openrouter` inside the loaded skill's base directory. Claude shows that directory when the skill loads. Use its absolute path, followed by `/scripts/openrouter`. Never guess a home-directory path, choose another installed copy, or substitute a command from PATH. If the loaded skill's base directory is unknown, report the path as unknown. The script needs only Python 3 and calls `https://openrouter.ai/api/v1`.

## Key

The CLI reads `OPENROUTER_API_KEY` from the environment. If that is empty, it reads the file named by `OPENROUTER_KEY_FILE`. The file holds the bare key or a `.env` line `OPENROUTER_API_KEY=<key>`.

Keep the key out of commands, output, logs and commits. Refer to it only as `$OPENROUTER_API_KEY`.

## Check the price

1. Run `"$router" list "$filter"`. Check token rates, request fees and other charges. A dash (`-`) means no request fee was listed. The free marker requires both token rates and every other listed price to be zero. A `:free` suffix alone proves nothing.
2. Show a short selection with prices. For a named task, recommend two or three models and explain each choice. Stop after the quote for a price enquiry.
3. Before `ask` or `compare`, confirm permission to send the prompt and spend credit. A comparison sends two requests. Set a positive token limit per reply. It does not cap input charges or fixed fees.

## Run a command

Use `"$router" <command> --help` for all flags. Use `-` to read the prompt from stdin.

```bash
"$router" ask "$model" "$prompt" --max-tokens "$limit"
"$router" ask "$model" - --max-tokens "$limit" < handoff.md
"$router" compare "$model" "$other" "$prompt" --max-tokens "$limit"
```

Compare two different model IDs on the same prompt. Check the exit status before using any answer. Report the cost from stderr. Unknown cost does not mean zero.

## Launch a coding session

`"$router" launch "$model"` prints a command for the user to run in another terminal. Use `--tool claude`, `--tool codex` or `--tool env` for one command. Printing it and listing models cost no credit. The new session can spend credit.

- Claude Code uses the Anthropic-compatible endpoint. It can warn about an unknown context window.
- Codex uses the Responses API through `-c` overrides. Its system prompt and project instructions can add many input tokens.
- Check the tool calling warning. A model without tool calling cannot drive a coding agent.
- Run `opencode models` and check the OpenRouter entries. If the model is absent, report its availability as unknown.

## Errors

Never retry a charged call automatically. A malformed stream, a missing completion marker or an empty answer means the reply failed. If either comparison fails, report the error and identify any valid answer separately.

| Message | Action |
|---|---|
| `no API key` | Set `OPENROUTER_API_KEY` or `OPENROUTER_KEY_FILE`. |
| `HTTP 401` | Check for an invalid or revoked key. |
| `HTTP 402` | Report insufficient credit. Do not retry. |
| `unknown model` | Run `list` with a filter to check the ID. |
