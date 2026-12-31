# Working agreement

Use the same method with any model. Respect the project's rules, the user's scope and the host's permissions. A question needs an answer. A behaviour change needs evidence. A blind participant works only from the assigned packet.

## Start with one request

A team can add this paragraph to its project instructions. Replace the brackets with project facts. Keep the project's existing safety and review rules.

> Our users need [outcome]. Use [project decision or measure] to judge tradeoffs. Protect [constraint]. Verify with [command or observation]. For changes, follow the shared software-factory guide at [path to SKILL.md]. Read only the relevant companion instructions. Before handoff, check the result against the original request. Report missing proof.

For an agent without native skill support, give it this file and the [change guide](../skills/software-factory/SKILL.md) as plain text. Use the host's own tools. If it cannot run a required check, name the gap. Never change a requested model silently.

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
