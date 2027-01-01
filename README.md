# kstack

Kstack gives people and coding agents a shared way to decide what to build, make the change and check the result.
Start with [one request](docs/working-agreement.md#start-with-one-request). Use the [change guide](skills/software-factory/SKILL.md) as plain text or install the [factory profile](INSTALL.md#install-one-skill-or-a-profile). Each project defines what success means.

The core pack holds skills from seven upstream families: [Addy Osmani's agent skills](https://github.com/addyosmani/agent-skills), [pstack](https://github.com/backnotprop/pstack), [tstack](https://github.com/t3dotgg/tstack), [rstack](https://github.com/michaelshimeles/rstack), [Matt Pocock's skills](https://github.com/mattpocock/skills), [Kun Chen's tools](https://github.com/kunchenguid) and [Emil Kowalski's design skills](https://github.com/emilkowalski/skills).
It also includes skills of its own, written from real fleet workflows.
Each copied skill keeps an `UPSTREAM.md` with its source commit and licence. Star and follow the upstream repositories for the newest versions.

[compact-adviser](https://github.com/kunchenguid/compact-adviser) is available as a complete plugin from its upstream repository.

[`vision`](skills/vision/) comes from [Kun Chen's vision repository](https://github.com/kunchenguid/vision). It drafts and stress-tests a project vision with an interactive review board.
[`vision-md-triage-verdict`](skills/vision-md-triage-verdict/) is a separate skill from [grok-ship](https://github.com/kunchenguid/grok-ship), not part of the vision package.

```bash
npx skills add karanmrn/kstack
```

[Install project verification](docs/verification.md) to collect independent reviews, compare skill edits and measure performance across repositories.

See [INSTALL.md](INSTALL.md) for installation and updates, and [CATALOG.md](CATALOG.md) for skill descriptions, sources, licences and invocation modes.
From a checkout, [preview one skill with its companions or choose a profile](INSTALL.md#install-one-skill-or-a-profile).
Optional design, research and workflow skills use the [optional installer](INSTALL.md#optional-skills).
See the [routing index](docs/routing-index.md) to find skills by task.
See the [working agreement](docs/working-agreement.md) for examples and a starter paragraph for your project.

Read the [trial results for 17 kstack skills](docs/results.md) or [contribute a skill](CONTRIBUTING.md) with the [skill template](docs/skill-template.md).

## Start with a task

Install the skills above, then give one of these prompts to your agent. Replace the placeholders with your evidence. Some skills require an explicit request. Claude sync makes skills explicit-only by default. See [invocation modes](CATALOG.md#invocation-modes).

### Decide whether a change is worth making

Install the [decide profile](INSTALL.md#install-one-skill-or-a-profile) or select one skill. Name the skill in your request.

- [design-principles](skills/design-principles/) helps when two good choices conflict. Try `Use design-principles to decide when we should trade image quality for speed. Give a counterexample.`
- [project-goals](skills/project-goals/) defines what would count as success. Try `Use project-goals to check whether faster uploads mean more people finish their submission.`
- [empirical-research](skills/empirical-research/) checks a claim. Try `Use empirical-research to compare the two runs. Did both versions actually upload the same files?`

Keep project decisions in their existing home. For a missed bug, [show an earlier check rejecting it](skills/working-agreement/SKILL.md#fix-and-verify).

### Diagnose a red check

Prompt: `Use ci-failure-attribution to investigate <check and run link> on <change commit> against <base commit>.`

The [CI failure attribution](skills/ci-failure-attribution/) report gives commands, environments, signatures, results, evidence and one verdict: new, inherited, environmental or unknown. Example output: `change: <commit>, base: <commit>, command: <check>, results: base unavailable, verdict: unknown`.

Next, investigate the evidence or restore the required check. Do not bypass it.

### Assess an old branch safely

Prompt: `Use audit-agent-worktrees to audit <repository and old branch>. Report only. Do not remove or change anything.`

The [worktree audit](skills/audit-agent-worktrees/) returns an inventory with evidence and a keep, ask or safe-to-delete classification for each copy. Example output: `path: <worktree>, branch: <branch>, evidence: unpushed commit, classification: ask`.

Next, request approval for each proposed backup or removal. An audit does not approve those actions.

### Verify a delivery

Prompt: `Use delivery-verification to check <change and acceptance criteria> against <base commit>, including the merged and deployed revisions.`

Install [working-agreement](skills/working-agreement/) and [pr-proof-images](skills/pr-proof-images/) too. The [delivery verification](skills/delivery-verification/) report separates tested source, CI, merged revision and deployment. Each stage is verified, stale, unknown or not applicable. Example output: `tested source: verified, CI: unknown, merge: not applicable, deployment: unknown`.

Next, obtain missing evidence or repeat stale checks. The report does not authorise a merge or deployment.

## Fork and use

1. Fork [kstack on GitHub](https://github.com/karanmrn/kstack).
2. Install your fork with `npx skills add <your-github-user>/kstack`. See [INSTALL.md](INSTALL.md) for other options.
3. Keep the copyright and licence notices when you copy or share the code or skills.

## License

kstack's own code and documentation are licensed under the [MIT License](LICENSE).
Third-party skills retain their upstream licences, recorded in each vendored skill's `UPSTREAM.md` and in [kstack.json](kstack.json).
The referenced [kun](https://github.com/kunchenguid/kun) skill has no recorded licence and is not vendored.

## Skills

<!-- kstack:skills:start -->
| Skill | Purpose | Source |
|---|---|---|
| [`api-and-interface-design`](skills/api-and-interface-design/) | Guides stable API and interface design. | Addy Osmani |
| [`browser-testing-with-devtools`](skills/browser-testing-with-devtools/) | Tests in real browsers via Chrome DevTools MCP. | Addy Osmani |
| [`ci-cd-and-automation`](skills/ci-cd-and-automation/) | Automates CI/CD pipeline setup. | Addy Osmani |
| [`code-review-and-quality`](skills/code-review-and-quality/) | Conducts multi-axis code review. | Addy Osmani |
| [`code-simplification`](skills/code-simplification/) | Simplifies code for clarity. | Addy Osmani |
| [`constraint-driven-development`](skills/constraint-driven-development/) | Establishes a project's quality bar as a written contract and stops agents quietly lowering it. | Addy Osmani |
| [`context-engineering`](skills/context-engineering/) | Optimizes agent context setup. | Addy Osmani |
| [`debugging-and-error-recovery`](skills/debugging-and-error-recovery/) | Guides systematic root-cause debugging. | Addy Osmani |
| [`deprecation-and-migration`](skills/deprecation-and-migration/) | Manages deprecation and migration. | Addy Osmani |
| [`documentation-and-adrs`](skills/documentation-and-adrs/) | Records decisions and documentation, and detects when documentation has drifted from the code it describes. | Addy Osmani |
| [`doubt-driven-development`](skills/doubt-driven-development/) | Subjects every non-trivial decision to a fresh-context adversarial review before it stands. | Addy Osmani |
| [`frontend-ui-engineering`](skills/frontend-ui-engineering/) | Builds production-quality, accessible, responsive user-facing UIs. | Addy Osmani |
| [`git-workflow-and-versioning`](skills/git-workflow-and-versioning/) | Structures git workflow practices. | Addy Osmani |
| [`idea-refine`](skills/idea-refine/) | Refines raw ideas into sharp, actionable concepts through structured divergent and convergent thinking. | Addy Osmani |
| [`incremental-implementation`](skills/incremental-implementation/) | Delivers changes incrementally in thin, verifiable slices. | Addy Osmani |
| [`interview-me`](skills/interview-me/) | Extracts what the user actually wants instead of what they think they should want. | Addy Osmani |
| [`observability-and-instrumentation`](skills/observability-and-instrumentation/) | Instruments code so production behavior is visible and diagnosable. | Addy Osmani |
| [`performance-optimization`](skills/performance-optimization/) | Optimizes application performance across frontend, backend, queries, and databases. | Addy Osmani |
| [`planning-and-task-breakdown`](skills/planning-and-task-breakdown/) | Breaks work into ordered tasks. | Addy Osmani |
| [`security-and-hardening`](skills/security-and-hardening/) | Hardens code against vulnerabilities. | Addy Osmani |
| [`shipping-and-launch`](skills/shipping-and-launch/) | Prepares production launches. | Addy Osmani |
| [`source-driven-development`](skills/source-driven-development/) | Grounds every implementation decision in official documentation. | Addy Osmani |
| [`spec-driven-development`](skills/spec-driven-development/) | Creates specs before coding. | Addy Osmani |
| [`test-driven-development`](skills/test-driven-development/) | Drives development with tests using the red-green-refactor loop. | Addy Osmani |
| [`using-agent-skills`](skills/using-agent-skills/) | Discovers and invokes agent skills. | Addy Osmani |
| [`architect`](skills/architect/) | Sketch types, signatures, and module structure before code, then stay in the loop while implementation fills in. | pstack |
| [`arena`](skills/arena/) | Spawn N parallel candidates at the same task, pick a base, graft the strongest parts of the losers into it. | pstack |
| [`automate-me`](skills/automate-me/) | Use for "automate me", "create/update/refresh my -mode skill", "turn/capture my preferences or working style into a skill", or wanting... | pstack |
| [`benchmark-checklist`](skills/benchmark-checklist/) | Vet a perf measurement (limiter, tuning, limits, errors, repeatability, relevance, and whether the work happened) before you report or... | pstack |
| [`blast-radius`](skills/blast-radius/) | Find what a change could break somewhere else before it ships, beyond the diff, and prove the one fact it's safe because of by running... | pstack |
| [`bro`](skills/bro/) | Restate the last message in plain human language, with no jargon. | pstack |
| [`correct`](skills/correct/) | Find the mistakes agents keep repeating in this repo and make each one impossible. | pstack |
| [`create-formal-verification-skill`](skills/create-formal-verification-skill/) | Generate a project-local skill that formally verifies the code where a bug costs the most and tests reach the least, in any language,... | pstack |
| [`create-verification-skill`](skills/create-verification-skill/) | Generate a project-local verification skill that drives your app the way a user does - any language, framework, or platform. | pstack |
| [`figure-it-out`](skills/figure-it-out/) | Design an auditable playbook when no narrower one fits: a large migration, an ambitious multi-part change, or work a human reviews after... | pstack |
| [`how`](skills/how/) | Use for "how does X work", code walkthroughs before changing something, and placement / ownership / layering questions ("where should... | pstack |
| [`in-your-own-words`](skills/in-your-own-words/) | Restate in your own words what you think the user's goals are and what problem they're trying to solve. | pstack |
| [`interrogate`](skills/interrogate/) | Use for "interrogate", "adversarial review", "multi-model review", "challenge this", "stress test this code", "find blind spots", or... | pstack |
| [`ketchup`](skills/ketchup/) | Catch the user up on what changed in this chat since their last message, in plain words and small visuals. | pstack |
| [`ketchup-video`](skills/ketchup-video/) | Catch the user up like /ketchup, with a short subtitled video of slides for what happened and the waiting calls as text under it. | pstack |
| [`maintain-formal-verification-skill`](skills/maintain-formal-verification-skill/) | Bring a project's formal verification back in line with the code after the code changes: find the commits that touched verified code,... | pstack |
| [`maintain-verification-skill`](skills/maintain-verification-skill/) | Periodic pass that keeps a project's verification skill and feature map honest: parallel source readers per feature, one live session... | pstack |
| [`make-bot-ui`](skills/make-bot-ui/) | Use when building a custom UI (page, dashboard, buttons) that should wake a Grok Bot over a webhook, when the user must provide a... | pstack |
| [`no-comments`](skills/no-comments/) | Spawn Comment Sicko, fix accepted findings, and offer encodings for claimed constraints. | pstack |
| [`no-prose`](skills/no-prose/) | Audit unstructured agent-facing prose, replace enforceable rules with code, types, lints, and tests, and prune remaining text by blinded... | pstack |
| [`poteto-help`](skills/poteto-help/) | Guides users through pstack setup, /poteto-mode, and picking the skill, playbook, or principle for a task. | pstack |
| [`poteto-mode`](skills/poteto-mode/) | poteto's agent style for concise, detailed responses, deliberate subagents, unslopped prose, simple code, and verified work. | pstack |
| [`principle-attack-the-premise`](skills/principle-attack-the-premise/) | Apply when two or more fixes that share one premise have failed the same gate. | pstack |
| [`principle-boundary-discipline`](skills/principle-boundary-discipline/) | Apply when wiring validation, error handling, or framework adapters. | pstack |
| [`principle-build-the-lever`](skills/principle-build-the-lever/) | Apply to any non-trivial work, not just bulk work: edits, migrations, analyses, checks. | pstack |
| [`principle-encode-lessons-in-structure`](skills/principle-encode-lessons-in-structure/) | Apply when you catch yourself writing the same instruction a second time, or notice a recurring correction. | pstack |
| [`principle-exhaust-the-design-space`](skills/principle-exhaust-the-design-space/) | Apply when facing a novel UI interaction or architectural decision with no precedent in the codebase. | pstack |
| [`principle-experience-first`](skills/principle-experience-first/) | Apply when product, UX, or feature-scope tradeoffs come up. | pstack |
| [`principle-explain-the-number`](skills/principle-explain-the-number/) | Apply before you measure, and before you trust, report, or act on a number you measured: a speedup, a regression, a throughput, a... | pstack |
| [`principle-fix-root-causes`](skills/principle-fix-root-causes/) | Apply when debugging. | pstack |
| [`principle-foundational-thinking`](skills/principle-foundational-thinking/) | Apply before writing logic: choosing core types and data structures, sequencing scaffold-vs-feature work, asking what concurrent actors... | pstack |
| [`principle-guard-the-context-window`](skills/principle-guard-the-context-window/) | Apply when context is filling up: large outputs, long files, repeated reads, fan-out planning. | pstack |
| [`principle-laziness-protocol`](skills/principle-laziness-protocol/) | Apply when refactoring, evaluating diff size, or tempted to add abstractions, layers, or signal threading. | pstack |
| [`principle-make-operations-idempotent`](skills/principle-make-operations-idempotent/) | Apply when designing commands, lifecycle steps, or processing loops that run amid crashes, restarts, and retries. | pstack |
| [`principle-migrate-callers-then-delete-legacy-apis`](skills/principle-migrate-callers-then-delete-legacy-apis/) | Apply when introducing a new internal API while old callers still exist. | pstack |
| [`principle-minimize-reader-load`](skills/principle-minimize-reader-load/) | Apply when reviewing or shaping code that's hard to trace. | pstack |
| [`principle-model-the-domain`](skills/principle-model-the-domain/) | Apply when writing stateful logic, or when code branches a lot or repeats a shape assumption across files. | pstack |
| [`principle-never-block-on-the-human`](skills/principle-never-block-on-the-human/) | Apply when tempted to ask 'should I do X?' on reversible work. | pstack |
| [`principle-outcome-oriented-execution`](skills/principle-outcome-oriented-execution/) | Apply during planned rewrites and migrations with explicit phase boundaries. | pstack |
| [`principle-prove-it-works`](skills/principle-prove-it-works/) | Apply after completing a task, before declaring done. | pstack |
| [`principle-redesign-from-first-principles`](skills/principle-redesign-from-first-principles/) | Apply when integrating a new requirement into an existing design. | pstack |
| [`principle-separate-before-serializing-shared-state`](skills/principle-separate-before-serializing-shared-state/) | Apply when concurrent actors might write to the same file, branch, key, or state object. | pstack |
| [`principle-sequence-verifiable-units`](skills/principle-sequence-verifiable-units/) | Apply to multi-step work (sweeps, migrations, runs of similar edits) and to how you stack commits and PRs. | pstack |
| [`principle-subtract-before-you-add`](skills/principle-subtract-before-you-add/) | Apply when sequencing an addition, refactor, or rewrite. | pstack |
| [`principle-test-behavior-not-implementation`](skills/principle-test-behavior-not-implementation/) | Apply when you write, change, or keep a test. | pstack |
| [`principle-type-system-discipline`](skills/principle-type-system-discipline/) | Apply when designing types, reviewing a function signature, or writing code in any statically-typed language. | pstack |
| [`recall`](skills/recall/) | Reconstruct your recent working context from your own chat history, live state, and the shared record (user reports, prior fixes,... | pstack |
| [`reflect`](skills/reflect/) | Mine the active transcript for durable learnings and route each to a concrete edit on an existing skill. | pstack |
| [`reframe`](skills/reframe/) | Teach the expert words for what the operator is building, borrow words from neighboring fields that solved the same problem, then... | pstack |
| [`setup-pstack`](skills/setup-pstack/) | Configure which models pstack uses per role and at what reasoning budget. | pstack |
| [`sharpen`](skills/sharpen/) | Make a task deeper, not bigger, then rewrite the prompt. | pstack |
| [`show-me-your-work`](skills/show-me-your-work/) | Keep a reviewable decision trail for long-running or unattended work: a TSV log with one row per decision (what, why, evidence, result). | pstack |
| [`statechart`](skills/statechart/) | Model a feature as a statechart, test every transition, or render TLA+ and Lean 4 results. | pstack |
| [`swarm`](skills/swarm/) | Fan out N parallel workers, drain them, and return one report. | pstack |
| [`tdd`](skills/tdd/) | Use only when the user explicitly asks for TDD, a failing test, or a regression test, OR when the bug has an obvious cheap local test... | pstack |
| [`teach`](skills/teach/) | Explain a body of work plainly so a person actually understands it. | pstack |
| [`technical-writing`](skills/technical-writing/) | Layered technical-writing standard: Diátaxis structure, Google developer style sentences, STE instruction rules, Global English syntax. | pstack |
| [`typescript-best-practices`](skills/typescript-best-practices/) | TypeScript best practices. | pstack |
| [`unslop`](skills/unslop/) | Cut AI tells from any writing. | pstack |
| [`why`](skills/why/) | Use for 'why does X work this way', 'why we picked Y', design rationale, regressions, postmortems, or data-backed thresholds. | pstack |
| [`babysit-pr`](skills/babysit-pr/) | Monitor a pull request through review and CI. | tstack |
| [`catch-up`](skills/catch-up/) | Use when the user explicitly requests an assessment of an old branch or work thread. | tstack |
| [`council`](skills/council/) | Trigger this if the user says 'council'. | tstack |
| [`file-pr`](skills/file-pr/) | File a concise pull request. | tstack |
| [`full-send`](skills/full-send/) | Use when the user explicitly requests the full-send delivery workflow for a named change. | tstack |
| [`full-stop`](skills/full-stop/) | Use when the user explicitly requests the full-stop delivery workflow for a named change. | tstack |
| [`leaving-pr-comments`](skills/leaving-pr-comments/) | Use whenever leaving comments on GitHub. | tstack |
| [`modernize`](skills/modernize/) | For getting old prs up to date. | tstack |
| [`sol-loop`](skills/sol-loop/) | Use when the user says "sol loop". | tstack |
| [`takeover`](skills/takeover/) | Take over existing work. | tstack |
| `before-and-after` (link-only) | Upstream does not allow redistribution, so kstack links it instead of copying it. | rstack |
| `code-structure` (link-only) | Upstream has no licence, so kstack links it instead of copying it. | rstack |
| `evidence-driven-testing` (link-only) | Upstream has no licence, so kstack links it instead of copying it. | rstack |
| [`greploop`](skills/greploop/) | Address Greptile feedback on a PR, MR, or shelved changelist through bounded review and fix cycles. | rstack |
| [`greploop-apps`](skills/greploop-apps/) | Run the greploop workflow with the @greptile-apps trigger when the normal trigger refuses a large PR. | rstack |
| `new-feature` (link-only) | Upstream has no licence, so kstack links it instead of copying it. | rstack |
| [`ask-matt`](skills/ask-matt/) | Ask which skill or flow fits your situation. | Matt Pocock |
| [`claude-handoff`](skills/claude-handoff/) | Hand the current conversation off to a fresh background agent that picks up the work immediately. | Matt Pocock |
| [`code-review`](skills/code-review/) | Review the changes since a fixed point (commit, branch, tag, or merge-base) along two axes: Standards (does the code follow this repo's... | Matt Pocock |
| [`codebase-design`](skills/codebase-design/) | Shared vocabulary for designing deep modules. | Matt Pocock |
| [`diagnosing-bugs`](skills/diagnosing-bugs/) | Diagnosis loop for hard bugs and performance regressions. | Matt Pocock |
| [`domain-modeling`](skills/domain-modeling/) | Build and sharpen a project's domain model. | Matt Pocock |
| [`ea`](skills/ea/) | Your executive assistant: hand it anything, it remembers what it learns, and you never manage its context. | Matt Pocock |
| [`git-guardrails-claude-code`](skills/git-guardrails-claude-code/) | Set up Claude Code hooks to block dangerous git commands (push, reset --hard, clean, branch -D, etc.) before they execute. | Matt Pocock |
| [`grill-me`](skills/grill-me/) | A relentless interview to sharpen a plan or design. | Matt Pocock |
| [`grill-with-docs`](skills/grill-with-docs/) | A relentless interview to sharpen a plan or design, which also creates docs (ADR's and glossary) as we go. | Matt Pocock |
| [`grilling`](skills/grilling/) | Grill the user relentlessly about a plan, decision, or idea. | Matt Pocock |
| [`handoff`](skills/handoff/) | Compact the current conversation into a handoff document for another agent to pick up. | Matt Pocock |
| [`implement`](skills/implement/) | Implement a piece of work based on a spec or set of tickets. | Matt Pocock |
| [`implement-spec`](skills/implement-spec/) | Implement the result of /to-spec and /to-tickets in code. | Matt Pocock |
| [`improve-codebase-architecture`](skills/improve-codebase-architecture/) | Scan a codebase for deepening opportunities, present them as a visual HTML report, then grill through whichever one you pick. | Matt Pocock |
| [`loop-me`](skills/loop-me/) | Grill me about specs for the workflows I want to build, within this workspace. | Matt Pocock |
| [`migrate-to-shoehorn`](skills/migrate-to-shoehorn/) | Migrate test files from `as` type assertions to @total-typescript/shoehorn. | Matt Pocock |
| [`pr`](skills/pr/) | Use when writing a PR body. | Matt Pocock |
| [`research`](skills/research/) | Investigate a question against high-trust primary sources and capture the findings as a Markdown file in the repo. | Matt Pocock |
| [`resolving-merge-conflicts`](skills/resolving-merge-conflicts/) | Use when you need to resolve an in-progress git merge/rebase conflict. | Matt Pocock |
| [`retro`](skills/retro/) | Conduct a retrospective on a coding session. | Matt Pocock |
| [`scaffold-exercises`](skills/scaffold-exercises/) | Create exercise directory structures with sections, problems, solutions, and explainers that pass linting. | Matt Pocock |
| [`setup-matt-pocock-skills`](skills/setup-matt-pocock-skills/) | Configure this repo for the engineering skills: set up its issue tracker, triage label vocabulary, and domain doc layout. | Matt Pocock |
| [`setup-ts-deep-modules`](skills/setup-ts-deep-modules/) | Wire dependency-cruiser into a TypeScript repo so each package is a deep module, with implementation hidden in subfolders and reachable... | Matt Pocock |
| [`to-questionnaire`](skills/to-questionnaire/) | Turn a decision you can't fully answer into a questionnaire for someone else to fill in. | Matt Pocock |
| [`to-spec`](skills/to-spec/) | Turn the current conversation into a spec and publish it to the project issue tracker: no interview, just synthesis of what you've... | Matt Pocock |
| [`to-tickets`](skills/to-tickets/) | Break a plan, spec, or the current conversation into a set of tracer-bullet tickets, each declaring its blocking edges, published to the... | Matt Pocock |
| [`triage`](skills/triage/) | Move issues and external PRs through a state machine of triage roles, categorise, verify, grill if needed, and write agent-ready briefs. | Matt Pocock |
| [`wait-what`](skills/wait-what/) | Stop. That last message did not land: re-pitch it. | Matt Pocock |
| [`wayfinder`](skills/wayfinder/) | Plan a huge chunk of work (more than one agent session can hold) as a shared map of decision tickets on your issue tracker, and resolve... | Matt Pocock |
| [`wizard`](skills/wizard/) | Generate an interactive bash wizard that walks a human through steps only they can perform. | Matt Pocock |
| [`writing-beats`](skills/writing-beats/) | Writing, exploit; assemble raw material into a journey of beats, grounding each term before a beat leans on it. | Matt Pocock |
| [`writing-for-agents`](skills/writing-for-agents/) | Writing documents for agents. | Matt Pocock |
| [`writing-fragments`](skills/writing-fragments/) | Writing, explore: mine raw fragments, no structure yet. | Matt Pocock |
| [`writing-shape`](skills/writing-shape/) | Writing, exploit: shape raw material into an article, paragraph by paragraph. | Matt Pocock |
| [`14-day-stale-pr-close`](skills/14-day-stale-pr-close/) | Use to close contributor PRs that have been waiting on the author for stale-days with no author push, comment, or review. | Kun Chen |
| [`ahoy`](skills/ahoy/) | Use when the captain explicitly says ahoy or /ahoy, or asks for a session recap of what happened since they last spoke, plus any visibly... | Kun Chen |
| [`axi`](skills/axi/) | Agent eXperience Interface (AXI) - ergonomic standards for building CLI tools that agents use via shell execution. | Kun Chen |
| [`chrome-devtools-axi`](skills/chrome-devtools-axi/) | Control a Chrome browser session through the chrome-devtools-axi CLI - navigate, snapshot, click, fill forms, run JavaScript, inspect... | Kun Chen |
| [`gh-axi`](skills/gh-axi/) | Operate GitHub through the gh-axi CLI - issues, pull requests, discussions, stacked PRs, workflow runs, workflows, releases,... | Kun Chen |
| [`gnhf`](skills/gnhf/) | Use when the user asks to run GNHF, says they are going to sleep or leaving and wants an agent-managed coding run, asks to supervise,... | Kun Chen |
| `kun` (link-only) | Summon Kun to solve your problems. | Kun Chen |
| [`lavish`](skills/lavish/) | Turn complex or visual agent responses into rich, reviewable HTML artifacts (HTML files) the user can annotate and send feedback on,... | Kun Chen |
| [`no-mistakes`](skills/no-mistakes/) | Validate your code changes through the no-mistakes pipeline - automated code review, tests, lint, docs, push, PR, and CI - before they... | Kun Chen |
| [`quota-axi`](skills/quota-axi/) | Report local Claude, Codex, Cursor, GitHub Copilot, Grok, Kimi, Z.AI, Alibaba, OpenCode Go, Antigravity, Command Code, MiniMax, MiMo,... | Kun Chen |
| [`stow`](skills/stow/) | Sweep the current conversation for durable knowledge - user preferences, project facts, operational gotchas, standing decisions, and... | Kun Chen |
| [`tasks-axi`](skills/tasks-axi/) | Manage a task backlog through the tasks-axi CLI - add, list, show, start, and complete tasks; track blocked-by dependencies, structured... | Kun Chen |
| [`vision`](skills/vision/) | Draft and stress-test a repository's vision - in an existing VISION.md, or otherwise as the Vision section of STRATEGY.md - then iterate... | Kun Chen |
| [`vision-md-triage-verdict`](skills/vision-md-triage-verdict/) | Use before final triage when VISION.md or STRATEGY.md contains the repository vision. | Kun Chen |
| [`whathappened`](skills/whathappened/) | Brief what just happened on a topic and map public opinion from X (Twitter) only. | Kun Chen |
| [`animate-expo`](skills/animate-expo/) | Build animations in React Native and Expo, making the decisions in the order that determines whether they feel right - should it... | Emil Kowalski |
| [`animation-vocabulary`](skills/animation-vocabulary/) | Reverse-lookup glossary that turns a vague description of a web animation or motion effect into its exact term ("the bouncy thing when a... | Emil Kowalski |
| [`apple-design`](skills/apple-design/) | Apple's approach to interface design and fluid, physical motion, translated for the web. | Emil Kowalski |
| [`ask-emil`](skills/ask-emil/) | Ask which skill or flow fits your situation. | Emil Kowalski |
| [`ask-sonner`](skills/ask-sonner/) | Guide to Sonner, the React toast library - install and wire up the Toaster, pick the right toast() call, promise and loading toasts,... | Emil Kowalski |
| [`break-ui`](skills/break-ui/) | Try to break a piece of UI by feeding it worst-case data - long names, unbreakable emails, one-letter names, missing fields, huge... | Emil Kowalski |
| [`choreograph`](skills/choreograph/) | Coordinate several elements that animate together - decide what moves, in what order, how much they overlap, and what stays still - so a... | Emil Kowalski |
| [`emil-design-eng`](skills/emil-design-eng/) | Build and polish UI motion and the invisible details that make an interface feel great. | Emil Kowalski |
| [`find-me-a-prompt`](skills/find-me-a-prompt/) | Look at a project and find which prompts from aiforui.dev/prompts are worth running on it, then run the one you pick. | Emil Kowalski |
| [`fix-layout-shift`](skills/fix-layout-shift/) | Fix interfaces that move when they shouldn't, in one component or across a whole app - content that jumps when fonts, images, or data... | Emil Kowalski |
| [`gestures`](skills/gestures/) | Build drag, swipe, and sheet interactions that track the finger 1:1 and stay interruptible. | Emil Kowalski |
| [`improve-animations`](skills/improve-animations/) | Review, audit, and fix motion that already exists, in a diff, a component, or a whole app. | Emil Kowalski |
| [`learn-taste`](skills/learn-taste/) | Turn a session's design corrections into rules, with their why, in DESIGN.md, a project skill, or a lint check. | Emil Kowalski |
| [`mobile-native`](skills/mobile-native/) | Make a web app feel native on a phone - the small CSS and meta-tag fixes that separate "a website in a browser" from something that... | Emil Kowalski |
| [`pick-ui-library`](skills/pick-ui-library/) | Pick the library for a frontend task from a curated list - primitives, toasts, drawers, command menus, OTP, numbers, charts,... | Emil Kowalski |
| [`prototype`](skills/prototype/) | Build multiple genuinely different versions of a UI piece you describe, rendered behind a visual picker so you can flip through them... | Emil Kowalski |
| [`ui-research`](skills/ui-research/) | Research a UI question before building - open the products, open-source components, and docs that solve it best, measure what they do... | Emil Kowalski |
| [`write-swift`](skills/write-swift/) | How to write modern Swift well - modeling with value types, Swift 6 data-race safety and approachable concurrency (@concurrent,... | Emil Kowalski |
| [`astra-loop`](skills/astra-loop/) | Use when the user says "astra loop", "boil the ocean", "100x", "extreme creativity", "think of every possibility", or "go all out". | kstack |
| [`audit-agent-worktrees`](skills/audit-agent-worktrees/) | Use when auditing old agent worktrees or loose clones for unpushed work, active owners and safe removal. | kstack |
| [`ci-failure-attribution`](skills/ci-failure-attribution/) | Use when a CI check fails and you need to determine whether the change caused the failure. | kstack |
| [`compare-builds`](skills/compare-builds/) | Use when comparing two viable implementations from the same base or arranging blind review of competing patches. | kstack |
| [`delegate-to-model`](skills/delegate-to-model/) | Use when requesting a second opinion or handing one bounded task to another authorised model and checking its result. | kstack |
| [`delivery-verification`](skills/delivery-verification/) | Use when verifying that a tested change matches the revision merged or deployed, including after integration changes. | kstack |
| [`design-principles`](skills/design-principles/) | Use when a recurring tradeoff needs a project rule, an exception, or a decision between two plausible choices. | kstack |
| [`empirical-research`](skills/empirical-research/) | Use when a proposed change or causal claim needs a comparison, a counterexample or a small experiment before a decision. | kstack |
| [`flaky-test-investigation`](skills/flaky-test-investigation/) | Use when a test fails intermittently or its result changes between runs or environments. | kstack |
| [`formal-verification`](skills/formal-verification/) | Select verification for a code change. | kstack |
| [`hill-climb`](skills/hill-climb/) | Use when the user asks for hill climb or an iterative four-model review against a measurable target. | kstack |
| [`host-policy-diagnosis`](skills/host-policy-diagnosis/) | Use when a skill appears installed but the host hides its command, selects a different copy or never invokes it automatically. | kstack |
| [`integration-rehearsal`](skills/integration-rehearsal/) | Use when two or more changes pass separately and you need to check them together before merge. | kstack |
| [`interrupted-work-recovery`](skills/interrupted-work-recovery/) | Use when an agent stops during an external operation and the outcome of one or more requests is uncertain. | kstack |
| [`land-batch`](skills/land-batch/) | Use when checking one to three proposed changes together before merge, isolating a failing batch or verifying release evidence for an... | kstack |
| [`mac-disk-cleanup`](skills/mac-disk-cleanup/) | Use when measuring or reclaiming space on a developer Mac. | kstack |
| [`megacook`](skills/megacook/) | Use when the user says "megacook" to divide work among available AI subscriptions by task difficulty. | kstack |
| [`openrouter`](skills/openrouter/) | Use when the user names OpenRouter or asks to list, price, compare or launch models through its API. | kstack |
| [`pr-proof-images`](skills/pr-proof-images/) | Use when a visible change needs before and after images in the PR body or a GitHub image upload fails. | kstack |
| [`project-goals`](skills/project-goals/) | Use when defining success for a project or subsystem, or deciding whether a reported metric proves a user outcome. | kstack |
| [`review-evidence-reconciliation`](skills/review-evidence-reconciliation/) | Use when reviewers disagree about a finding or cite different revisions of the same change. | kstack |
| [`skill-evaluation`](skills/skill-evaluation/) | Use when testing whether a new or changed agent skill improves task outcomes and triggers only for intended requests. | kstack |
| [`skill-install-verification`](skills/skill-install-verification/) | Use when verifying a skill pack installation, selected skill, family install, or upgrade preserves the expected files and dependencies. | kstack |
| [`skill-update-review`](skills/skill-update-review/) | Use when an upstream skill changes and a maintained local adaptation may be lost during a vendor refresh or sync. | kstack |
| [`software-factory`](skills/software-factory/) | Use when implementing a feature, fixing a bug, changing project behaviour or coordinating work from evidence to verified handoff. | kstack |
| [`supervise-agent-fleet`](skills/supervise-agent-fleet/) | Use when assigned to supervise multiple coding workers, review their pull requests or coordinate an approved merge wave. | kstack |
| [`user-guides`](skills/user-guides/) | Use when reviewing a past agent session to improve prompts and replies, or creating personal guides across coding tools. | kstack |
| [`working-agreement`](skills/working-agreement/) | Use when applying a working agreement to software tasks, including verification, delivery evidence, release authority and updates. | kstack |
<!-- kstack:skills:end -->
