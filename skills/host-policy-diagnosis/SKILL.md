---
name: host-policy-diagnosis
description: Use when a skill appears installed but the host hides its command, selects a different copy or never invokes it automatically.
---

# Diagnose skill activation

Keep the investigation read-only. Do not run the affected skill, change settings, sync or reinstall. Use the supplied snapshot when available.

1. Record the host, version if known, active project, skill name and failing request. Separate a missing command from a failed explicit invocation or a missed automatic match.
2. Trace the discovery paths for that host and project. List matching project, user and plugin copies, including aliases and symlink targets. A copy in another project can explain a missing command. Check the host's loaded list before assuming which copy wins.
3. Verify the active copy against a receipt or source record and the expected files. For example, compare `SKILL.md` with `diff -q "$expected/SKILL.md" "$installed/SKILL.md"`. Check policy files too. A matching name alone cannot identify the owner. Leave private, modified and uncertain copies untouched.
4. Read the relevant policy fields and overrides in scope. Omit unrelated settings and secrets. Check the host's effective policy and precedence before assigning a cause. Treat the following as separate controls.

   | Evidence | Effect to check |
   |---|---|
   | Claude `user-invocable: false` | The direct command is hidden. |
   | Claude `disable-model-invocation: true` | The model cannot select the skill automatically. |
   | Claude `skillOverrides` for this name | Check for `off` or `user-invocable-only`, including existing user choices. |
   | Codex `policy.allow_implicit_invocation: false` in `agents/openai.yaml` | The user must request the skill explicitly. |

5. Report each symptom, active path, ownership evidence, effective rule and smallest reversible remedy. Prefer the correct project or explicit invocation when that meets the request. If a setting change is necessary, name the exact key, current value and rollback. Leave the decision to the owner.

Give a safe retest for a fresh session, including the expected result. Automatic eligibility cannot guarantee selection. If the host permits activation, check whether the prompt matches the description. Mark unresolved causes unknown and name the missing evidence.
