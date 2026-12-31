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

## Select the first guide separately

For a host with a separate selection step, install the local client and factory profile. Start in a trusted project. Keep the selection prompt out of the conversation that answers the user.

1. Run `kstack-check route prompt`. Use its output as the system message in a fresh call with no tools. Send the original request as a separate user message.
2. Pass the raw reply on standard input to `kstack-check route read`. Never run it as a command. On failure, stop and check the choice and host settings. Do not guess a label or fall back to `none`.
3. On success, give the original task and the returned JSON `guide`, if present, to the working agent. Keep the original permissions and checks. A selection grants no authority.

Some models answer a formatting instruction inside the request. If the selector returned malformed text, keep the worker stopped. A host can make one fresh selection with `kstack-check route messages`. Pass the original request on standard input. The command prints a JSON pair of system and user messages with the request quoted as data. Send that pair only to the selector. Check its new reply with `route read` and retain the first miss in the evaluation. Stop on a second rejection. Never retry a disabled guide or widen the permitted list.

All three commands accept `--only` followed by the factory labels the host permits. Use the same list on both calls. An empty list permits only `none`. Without this flag, the client checks the three factory entry points against the project and shared files. It cannot see private host settings. Pass a narrower list when the host restricts discovery.

A project copy in `.agents/skills` takes precedence over the shared copy. The client accepts the standard Kstack header and automatic invocation policy. A disabled or unrecognised project copy blocks fallback. The client also respects `~/.agents/user-only-skills.txt`. A host with only native skills must enforce its own selection and read checks.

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
