---
name: user-guides
description: Use when creating or updating personal guides that help coding agents understand one user across tools.
---

# User guides

Create three short, private guides for one user. The current request and project rules take precedence over the guides.

1. **Mine history.** Ask which agent tools and history sources the user wants included. Read the available prompt history across those sources. Find repeated instructions, corrections, and cases where agents misunderstood the user. Record evidence and candidate rules privately. State which sources were unavailable. Merge counts are not a signal of prompt quality. An automated misreading detector was not reliable enough to trust.
2. **Confirm phrases.** Ask the user what each common phrase means, including its scope and limits. Record only meanings the user explicitly confirms as confirmed. Keep unanswered or inferred meanings separate and unconfirmed. The user's confirmation is the source of truth, not a detector or an inference.
3. **Write the guides.** Use the templates below. Replace placeholders with evidence and confirmed answers. Write USER.md rules as Always, Never, or Prefer directives. Keep each file short. Change rules in place when they change. Ask the user to review the guides before using them.
4. **Wire the tools.** Store the originals in a private repository. Add a pointer at each tool's global instruction location so it reads all three files at session start. Preserve existing instructions. Check each tool's current documentation and local configuration before editing. Examples: Claude Code can import each file with `@<path>`. A shared AGENTS.md can instruct Codex, opencode, and Grok to read the files. Hermes can use a pointer line in its SOUL.md. Adapt these examples to the tools and paths in use.
5. **Verify each tool.** Add a unique test phrase and answer to each guide: SOUL.md, VOICE.md, and USER.md. Ensure each answer appears nowhere else in the tool's context. Start a fresh session in each configured tool, for example with `codex exec` for Codex. Send a neutral first message, such as "Reply ready.", so the tool can load its startup files, including the guides. In the next message, ask one question per guide for its test phrase's answer without supplying the answer. Tell the tool not to read files or run tools while answering. Fail the check if the transcript shows a guide file read after the canary questions. Reads before the questions are authorised startup loads. Also ask about distinctive guide rules and confirmed phrases. Ask the tool to identify the guide and rule supporting each answer. Pass a tool only when all three canary answers are correct, the other answers match the guides, and the cited rules exist. A failed canary means the guide wiring is broken or unverified. Record each tool, question, answer, and result. Fix the wiring and repeat the fresh-session check. Report unavailable tools as unverified. After verification, ask the user to remove the canaries or keep them as harmless test lines.
6. **Make a public-safe copy only when needed.** Copy the guides separately and remove machine details, accounts, billing, private belongings, secrets, and other private details. Review the copy with the user before publication. Before pushing, inspect every commit reachable from the intended public branch for the removed lines, including earlier versions of the files. Use the private originals and removed text as search patterns without printing them into public logs. If any removed content appears, stop publication. Obtain an authorised clean public history and repeat the check. Do not assume deleting a line in the latest commit removes it from history.

## Templates

```markdown
# SOUL.md
- Values: <value and how it affects work>
- How to work: <practice>
- Red lines: <boundary>
```

```markdown
# VOICE.md
- Structure: <how to lead and organise replies>
- Language and tone: <preferences>
```

```markdown
# USER.md
- Always <relevant context or action>.
- Never <boundary>.
- Prefer <working preference>.
- Always interpret "<phrase>" as <meaning and limits>. (confirmed)
```
