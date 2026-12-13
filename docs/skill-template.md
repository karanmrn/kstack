# Skill template

Copy only the contents of this block into `skills/<name>/SKILL.md`.
Replace each placeholder. Use the same name in the folder, frontmatter, and [manifest](../kstack.json).

```markdown
---
name: <name>
description: Use when <specific request or situation>.
---

# <Task>

Requires <tools, inputs, and companion skills>. If <required input> is missing, <safe response>.

1. Check <precondition> with `<command>`. Expect <observable result>.
2. Run `<command>` to <perform the task>. Stop if <condition requiring approval>.
3. Check <change> with `<independent check>`. Expect <specific output or file change>.
4. Report <result and supporting evidence>. Mark <unverified outcome> unknown if <evidence gap>.
```

## Pull request evidence

Use this table in the pull request. Keep trial data outside the installed skill.
Follow the [contribution guide](../CONTRIBUTING.md) to run both cases.

| Check | Evidence to include |
| --- | --- |
| Real task | Give the input, prompt, command, model, expected outcome, and observed output or file change. |
| Negative case | Remove a required input or use an out-of-scope request. Record the expected response and what the agent did. |
| Licence | State that you wrote the skill under the [MIT licence](../LICENSE) or link the upstream licence and notices at the pinned commit. |
| Clean install | Give the install command, selected skill, loaded copy, dependencies, and comparison with the proposed files. |
| Limits | Mark each case pass, fail, or unconfirmed. Include retries and any actions that ran only in preview. |
