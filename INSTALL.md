# Install and update kstack

## Install

For automatic selection, [set up the short startup instructions](docs/working-agreement.md#start-with-one-request) once per host. The factory profile installs the guides. Skill installation alone cannot control how a host selects them.

For a model without a skill installer, start with the [working agreement](docs/working-agreement.md). Give the agent the relevant Markdown files from a trusted checkout. Point it at the project's own rules and tests. This path needs no account with a particular model provider.

Install the core pack for your agents:

```bash
npx skills add karanmrn/kstack
```

Add `-g` to install for your user instead of the current project. Add `-y` to skip the prompts.
The external `npx skills add karanmrn/kstack --skill <name>` command copies only the selected skill.
Use the [checkout installer](#install-one-skill-or-a-profile) to include its required companions.

For an upstream skill, you can also install it from its own repository. Then updates come straight from the author:

```bash
npx skills add backnotprop/pstack --skill architect
```

`kun` is link-only. Its repository has no licence, so kstack does not copy it. Install it from upstream:

```bash
npx skills add kunchenguid/kun --skill kun
```

## Install one skill or a profile

Run the checkout installer with Python 3.10 or later from a reviewed kstack checkout.
It copies core files from that checkout to `~/.agents/skills`, including local edits.
It leaves existing folders, links, host settings and lock files unchanged.

1. Preview one skill or a profile. Use a folder name from [CATALOG.md](CATALOG.md).

   ```bash
   python3 scripts/install.py --skill full-stop --preview
   python3 scripts/install.py --profile debug --preview
   python3 scripts/install.py --profile decide --preview
   python3 scripts/install.py --profile factory --preview
   ```

2. Check the resolved destination, source commits, proposed host policies and conflicts.
   The preview writes nothing and downloads nothing. It also accepts `--dry-run`.
   Host policies assume your agent discovers these files with clean settings.
   The Claude sync column applies only to copies that pass the ownership check. See [invocation modes](CATALOG.md#invocation-modes).

3. Remove `--preview` from the command you chose. Restart your agent if needed.

For example, `--skill full-stop` also installs `full-send`, which requires `sol-loop`, `file-pr` and `babysit-pr`.
The installer follows required calls until it has each skill once.
For conditional steps, add the companion when you need it.
For example, use `--skill full-stop --skill leaving-pr-comments` for a workflow that includes GitHub comments.
Reference-only links need no installation.

| Profile | Selected skills before required companions |
|---|---|
| `factory` | `software-factory`, `compare-builds`, `land-batch`, `skill-evaluation` |
| `debug` | `diagnosing-bugs`, `tdd`, `flaky-test-investigation` |
| `review` | `code-review`, `ci-failure-attribution`, `pr-proof-images` |
| `decide` | `design-principles`, `project-goals`, `empirical-research` |
| `delivery` | `full-stop`, `delivery-verification`, `leaving-pr-comments` |

The factory profile also installs the three decision guides. Agents can select
`software-factory` for implementation work, `compare-builds` for two viable
solutions and `land-batch` for merge preflight. You can still request each
skill by name. Selection grants no authority to delegate, merge or deploy.

Before a change, the coordinator checks related project evaluations and
permitted traces for earlier mistakes. It uses matching skills and tests
improvements to recurring failures against the current workflow and a run
without the skill. Raw traces stay private. Blind participants skip this step.

Install the [verification client](docs/verification.md) separately. Check
that its help lists `factory`, `brief`, `split`, `compare`, `platform` and `land`. Both review
modes must specify the JSON response format in the generated task.
Use a fresh isolated session for each blind assignment. Set
`KSTACK_BLIND=1` before launch. Keep the normal startup guides, hooks and
shared history out of that session. Check the packet for the instruction
to stop after the private handoff. If it is missing, update the client
before sending the packet. Run native platform checks in separate CI jobs.

For an upgrade, check the preview for preserved copies. Update only the
skills you intend to replace. If you want automatic selection in Claude,
remove any `user-invocable-only` override for those three skills.

### Update or restore a custom copy

1. Run the same preview from the reviewed revision. Keep the list of new and existing paths.
2. Check each conflict. A preserved copy can differ from the proposed version.
   A core destination without a usable `SKILL.md` blocks the install.
3. To replace a copy, move its folder or link to a separate backup directory outside the skills directory.
   Keep any relative link target in place. Leave custom copies you want to keep where they are.
4. Run the installer again. Check the new files before you discard any backups.
5. To roll back, move only the new copies aside. Restore the saved folders or links to their original paths.
   Restart your agent.

## Optional skills

The core pack remains the default.
The optional installer adds skills from pinned upstream commits to `~/.agents/skills`.
It leaves existing skill folders unchanged.
Each new folder includes an `UPSTREAM.md` with its source commit and upstream licence notice.
It requires Python 3, Git and network access.

```bash
python3 scripts/install.py --optional design --preview
python3 scripts/install.py --optional          # all optional families
python3 scripts/install.py --optional design   # one family
python3 scripts/install.py --optional research
python3 scripts/install.py --optional workflows
```

Run the script from a checkout of kstack.
The optional preview lists eligible pins and conflicts. Host policies and companions remain unknown until you inspect the upstream files.
See [CATALOG.md](CATALOG.md) for the optional skills, sources and licences.
The installer skips link-only skills. Use their catalogue links to access them upstream.

To reinstall an optional skill, move its existing folder outside `~/.agents/skills`.
Then rerun the optional installer for its family.
The installer uses the commit in `kstack.json`, which may differ from the latest upstream version.
It stops if a selected skill fails the licence check described under [Maintain this repository](#maintain-this-repository).

## Update

For reviewed kstack updates, follow [Daily sync](#daily-sync).
Then restart your agent so it loads the new skill files.

## Maintain this repository

`kstack.json` is the single source of truth.
Its `families` and `skills` entries define the core pack.
Its `profiles` map names to lists of core skills.
For each skill in `dependencies`, put unconditional calls in `required` and informational links in `reference_only`.
Map each `conditional` companion to the step that needs it. Only `required` adds skills automatically.
Its `optional` entries define the optional skills and their pinned commits.
The following steps select and copy core skills, then generate documentation for both sets.

1. Select the in-family skills from your installed-skill lock. This keeps kstack's own skills:

   ```bash
   python3 scripts/kstack.py select --lock ~/.agents/.skill-lock.json
   ```

2. Copy each upstream skill from its checkout's current `HEAD`. The script clones missing repositories into the directory that you give. It does not fetch existing checkouts or use the manifest's recorded commits. It writes `UPSTREAM.md` and skips skills without a redistributable licence. It also removes each folder in `skills/` that `kstack.json` does not list.

   The licence check uses all licence files in the nearest directory containing them, from the skill folder to the repository root.
   It also checks licence files inside the skill folder.
   The check accepts recognised MIT, Apache-2.0, BSD-2-Clause, BSD-3-Clause and ISC texts.
   It rejects missing or unrecognised licence texts.

   The command uses one checkout per source. It cannot reproduce different revisions from the same source in one pass.
   Before a bulk refresh, check the [historical revision retained in this refresh](docs/refresh-2026-11-16.md#restored-approved-skill).
   If a listed skill is missing or a copy fails, `vendor` keeps the existing skills tree and manifest.
   A skill with a non-redistributable licence is removed when the refresh succeeds.
   Preserve historical entries and their `UPSTREAM.md` files separately when refreshing the remaining skills.
   Before refreshing, inspect each skill's `UPSTREAM.md` for kstack adaptations.
   The vendor command overwrites these adaptations. Restore them before rendering the catalogue.

   ```bash
   python3 scripts/kstack.py vendor --upstream-root /tmp/kstack-upstream
   ```

3. Write `CATALOG.md`, the README skill table, and the generated sections of the [routing index](docs/routing-index.md):

   ```bash
   python3 scripts/kstack.py render
   ```

4. Run the combined tests. Install Python 3.10 or later, Node with npm, Bun, Bash and ShellCheck first.
   Use Node 22.18 through 22.x or Node 23.6 or later.

   ```bash
   ./scripts/test-all.sh
   ```

   The script installs dependencies in a temporary directory. It runs the Python and statechart suites,
   the pstack watcher tests and typecheck, and the template checks below.
   Run the command once with Node 24 first on `PATH` and once with Node 26 first.

   - The boundary check uses dependency-cruiser 18.9.1 with TypeScript 6.0.3.
     It requires a nonzero module count, rejects a private import and passes after the repair.
     It also checks that the wrapper rejects zero modules and unsupported TypeScript 7.0.2.
   - The wizard template must pass `bash -n` and ShellCheck.

   Before merging overlapping pull requests, check their combined revision in order:

   ```bash
   python3 scripts/check-integration.py feature/catalogue feature/routing
   ```

   Use pull request numbers or local Git refs. The command uses the local `master` commit.
   Update and inspect `master` before the check.
   The command fetches pull request heads from `origin` and merges in a temporary clone.
   It reports the input commits, combined commit, tool versions, conflicts, and test output.
   The test output includes skips. The command fails if rendering changes tracked or untracked files.
   It never pushes. Repeat the check if an input or `master` changes.
   The Python suite checks that generated files match that commit's manifest and skill files.

## Daily sync

One command keeps kstack in step with its upstream authors:

```bash
python3 scripts/kstack.py sync             # check, update, open a PR, set overrides
python3 scripts/kstack.py sync --dry-run   # report only; change nothing
```

The command does these steps:

1. It checks each source of each family in `kstack.json`, and each source of the optional skills.
   A skill is updated when its upstream folder or an ancestor licence file changes.
   Sync also rechecks each skill's effective licence, even when its recorded commit matches `HEAD`.
   A skill is new when its folder holds a `SKILL.md`, is anywhere in the source, and was not there at the recorded commit.
   Sync does not count a `SKILL.md` inside another skill folder. In a family source with no tracked skill, each skill is new.
   Sync never adds a source or a family. It cannot list the repositories of a wildcard source such as `kunchenguid/*`, so it checks only the matching sources that already have a skill.
2. It copies updated and new core skills into `skills/` and moves the pins of optional skills.
   If a copy fails during the refresh, sync keeps the existing skills tree and manifest.
   Sync reports missing upstream skills and retains their existing copies while applying other updates.
   Then it runs `render` as described above.
   A core skill with a recognised redistributable licence is held if its `UPSTREAM.md` records kstack adaptations.
   Sync does not overwrite a held skill.
   The summary names each held skill whose upstream changed, so that you can refresh it manually.
3. It commits in a temporary clone and opens one pull request from a `kstack-sync/` branch.
   If a sync pull request is open, it adds a commit and a comment to that pull request.
   The pull request body or comment lists risk flags first. It flags description changes,
   selected sensitive words in changed lines, new scripts or executables, and licence changes.
   For updated, new, held and deleted skills, the report shows available commit subjects and diff size.
   It includes a comparison link when a prior pin is available. Skill reports warn when history or comparisons are unavailable.
   If there is no commit, or you use `--no-pr`, sync prints any report to the terminal.
   It never pushes to the default branch.
4. It previews changes to `skillOverrides` in `~/.claude/settings.json` before applying them.
   It adds `"user-invocable-only"` only after checking installed files against the relevant kstack copy or upstream pin.
   A matching provenance note or install record identifies the skill for this check.
   It reports same-name folders and recognised aliases with uncertain ownership and leaves their settings unchanged.
   Project-only installations are not scanned unless sync is configured to scan them.
   The `agent_invocable` list in `kstack.json` exempts skills from new overrides.
   It lists `software-factory`, `compare-builds`, `land-batch` and six of Emil Kowalski's design skills:
   `emil-design-eng`, `improve-animations`, `gestures`, `mobile-native`, `fix-layout-shift` and `break-ui`.
   Sync preserves existing overrides, including choices for exempt skills. Remove an override yourself to restore its source policy.
   Sync preserves existing settings bytes and inserts new override entries.
   Sync does not change other keys or other skills. See `CATALOG.md` for host policies and their limits.
5. It prints one line for each author, for example `Matt Pocock: 2 updated, 1 new`.

Sync never installs discoveries. Review and merge the sync pull request before installing its skills.
To install core skills from the reviewed revision, check out its exact commit in a kstack clone.
Move existing core skill folders out of the target agent's skill directories before reinstalling them.
For a project install, run `npx skills add /path/to/reviewed/kstack` from the target project.
Replace `/path/to/reviewed/kstack` with the absolute path to the reviewed checkout.
For a global install, run `npx skills add . -g` from the reviewed checkout.
Select the same agents as the existing installation. This installs the reviewed files instead of a moving branch.
Optional skills remain opt-in. To update existing optional skills, move their folders out of `~/.agents/skills` first.
Run the pinned optional installer above from the same reviewed checkout for the families you want.
Use `--no-pr` to change the files in place without a commit. The deprecated `--no-install` flag has no effect.
The command needs Python 3, Git, network access and an authenticated `gh` CLI.

To add a skill of your own, create `skills/<name>/SKILL.md`, add an entry with `"source": "karanmrn/kstack"` to `kstack.json`, and run `render`.
Set the skill's frontmatter `name` to its folder name.
To accept a new core upstream family, add it to `families` in `kstack.json`, then run all four steps.
