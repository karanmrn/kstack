# Working agreement

Use the same method with any model. Respect the project's rules, the user's scope and the host's permissions. A question needs an answer. A behaviour change needs evidence. A blind participant works only from the assigned packet.

## Start with one request

Run `kstack-check instructions` once. Without an installation, use `python3 scripts/kstack-check instructions` from a trusted checkout. The command prints a short rule and writes nothing. Put the output in the host's global instructions or the project's existing agent guide. Keep the project's own checks. Add the user outcome, constraint and test that settle local choices.

For a host without native skills, give it access to the [change guide](../skills/software-factory/SKILL.md) as plain text. Keep specialist guides available on demand. Respect explicit invocation settings. Never change a requested model silently.

Test the setup from fresh sessions without naming a skill.

1. Ask a question. Check that the agent answers it without starting a build.
2. Request a harmless spelling correction. Check the diff and confirm the agent skipped the planning brief.
3. Request a one-line change to a default permission in a disposable project. Confirm the agent checked local policy, prepared the brief and tested both an allowed and a denied case.

Repeat after changing models or hosts. Verify actual reads and results. A listed skill alone cannot establish that an agent used it.

## Pick the next step

Use project instructions first. These links are options. Check each skill's invocation settings in the [catalogue](../CATALOG.md#invocation-modes). If it requires an explicit request, let the user choose it.

| Question | Start here | Stop when |
|---|---|---|
| Is a feature worth building? | [Project goals](../skills/project-goals/SKILL.md) or [empirical research](../skills/empirical-research/SKILL.md) | You have an observation that can change the choice. |
| Where does a rule belong? | [Codebase design](../skills/codebase-design/SKILL.md) | One owner can enforce the rule. |
| Who depends on a framework change? | [API and interface design](../skills/api-and-interface-design/SKILL.md) | You can check an existing caller and the new case. |
| Why does this fail? | [Bug diagnosis](../skills/diagnosing-bugs/SKILL.md) | The real path reproduces the symptom. |
| Can we accept a change? | [Delivery verification](../skills/delivery-verification/SKILL.md) | The tested revision and remaining gaps are clear. |

Use the [routing index](routing-index.md) for other tasks. Load the selected instructions and required companions only. Stop searching when you have enough to act.

## Check a real outcome

A team wants to add reminders because few people return. First check whether the invitation reaches a guest. Ask a host to send the link. Have a guest open it on another phone and reply. Check that the host sees the reply. If delivery fails, fix it before testing reminders. A successful reply still leaves repeat use unmeasured.

For a framework, an equivalent check is a working consumer. Run the same small project against the current and proposed versions. Verify the output and rejected inputs. A green build alone cannot show that an existing caller still works.

## Hand over the work

Report the result, the evidence and what remains unknown. Keep private examples local. Reproduce a repeated failure before proposing a shared rule. Keep the rule only if it improves unseen tasks without breaking unrelated work. Follow the [verification guide](verification.md).

- Merge a green PR when the project and the user authorise the merge. Confirm required checks and review are complete first.
- A PR that changes something a person can see carries before/after images uploaded to the PR body. Use `pr-proof-images`.
- Use a plain dash instead of an em dash.
- Do not add an agent as a commit co-author. Preserve existing human authorship and credits.
