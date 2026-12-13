---
name: no-prose
description: "Audit unstructured agent-facing prose, replace enforceable rules with code, types, lints, and tests, and prune remaining text by blinded ablation. Use for /no-prose."
disable-model-invocation: true
---

## Sibling dependencies

Before starting work, check that the required skills for this task are available to your agent.
- Required `principle-encode-lessons-in-structure`. If it is missing, stop and report: `npx skills add karanmrn/kstack --skill principle-encode-lessons-in-structure`.
- Before any edits, require `poteto-mode` if the requested workflow may reach ablation. An audit-only request does not require it. A single short file with only concise unencodable operational or policy guardrails does not require it if the Step 2 early-stop rule applies. If required and missing, stop and report: `npx skills add karanmrn/kstack --skill poteto-mode`.
Restart the agent if required to load an installed skill.


# No prose

Audit unstructured agent-facing text in scope, replace enforceable rules with executable code, types, lints, or tests, and keep only prose that proves its value under blinded ablation.

Scope defaults to the repository root, or to the directories and files the caller names.

Respect the requested scope and write permissions. An audit-only request permits no edits or deletions.
Before trials, check which material each recipient may receive and whether each run and its cost are authorised.
Do not send material to an unapproved recipient or run a paid trial without authority.
Use an authorised free local check when available. Otherwise report the trial as unavailable.
An incomplete trial is not evidence for pruning. Preserve the existing files until the required trials finish.

## 1. Inventory and classify

List every unstructured agent-facing file in scope, including `AGENTS.md`, `CLAUDE.md`, your harness's rules and skills folders (`.cursor/rules/**` and `.cursor/skills/**` in Cursor, `.claude/rules/**` and `.claude/skills/**` in Claude Code, `.agents/skills/**` in Codex, OpenCode, and others), and architecture or spec docs. For multi-file audits, record each file's byte size and total bytes before and after edits. Classify each individual claim, not just whole files, into restates code or types, mechanically enforceable, or irreducible judgment call.

## 2. Plan enforcement and deletion

Identify candidate changes using the **principle-encode-lessons-in-structure** skill. Do not edit or delete yet.

1. Identify claims that restate code, types, package scripts, or rules an existing linter or compiler check already enforces.
2. Plan to convert remaining mechanically enforceable claims in scope into types, typed APIs, lints whose error messages name the replacement, or tests. After trials, verify each new check fails on a real violation before deleting the replaced prose. Never leave duplicate prose beside the check.
3. Never delete an operational, runtime, or security rule based on a speculative sketch for code you did not inspect or edit. Keep operational, risk, and policy guardrails until real enforcing code exists and passes verification.
4. Plan concise survivors in always-on root files such as `AGENTS.md` and `CLAUDE.md`. Keep task-specific judgment calls in on-demand skills or path-scoped rules instead of moving them into always-on root files.

If no prose needs ablation, or a single short file contains only concise unencodable guardrails, report the plan. Apply authorised changes only. An audit-only request stops without edits. Otherwise complete Step 3 before editing or deleting any scoped file.

## 3. Run a blinded ablation eval on surviving prose

Follow the Eval playbook in the installed `poteto-mode` skill that passed the dependency check. Use it for blinding and grading hygiene whenever surviving prose remains to justify. The [public reference](https://github.com/karanmrn/kstack/blob/master/skills/poteto-mode/playbooks/eval.md) is optional.

1. Pick 1 or 2 representative real tasks from the repository, each with an objective rubric and automated stress or probe tests.
2. Pre-register the prune rule before running any arm. For example, drop the larger text set unless its median beats the smaller set by at least 2 points with no probe regressions.
3. Run 3 fresh isolated replicates per condition on clean commits that differ only in the text under test:
   - Condition A has the full current instructions and skills.
   - Condition B has domain-only instructions.
   - Condition C has minimal root instructions only, with zero skills and zero extra docs.
   Prepare trial variants only in authorised isolated copies. Preserve the scoped source files until the trials finish.
4. Audit every run's raw transcript for actual file opens and leaks. Distinguish files the agent actually opened from files merely sitting in the system prompt, and flag any cross-condition read of git history, sibling branches, or other runs.
5. Grade blinded diffs and built artifacts only. Strip branch names, commit SHAs, and agent notes before grading. Score with automated probe tests plus a separate judge model from another vendor, counterbalancing order for pairwise comparisons.

## 4. Report, prune by the rule, and encode failures

1. Report the scorecard across Conditions A, B, and C with medians, replicate spreads, and probe pass rates.
2. List every doc and skill that was never opened, every leak or blinding defect found in transcripts or artifacts, and every case where extra text helped or hurt.
3. Only when edits and deletion are authorised and all required trials are complete, apply the Step 2 changes and the pre-registered prune rule. Preserve files when authority or trial results are missing.
4. When edits are authorised, convert recurring failure modes into a test, type, or lint instead of adding new prose.
5. Report byte sizes before and after any authorised changes.
