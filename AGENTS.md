# Working on kstack

kstack is a curated pack of agent skills. This file tells a person or an agent how to change the repository. [INSTALL.md](INSTALL.md) tells people how to install the skills.

## How the repository works

- `kstack.json` is the single source of truth. It lists the upstream families, every core skill, the optional skills and their pinned commits.
- `skills/<name>/` holds one skill. A vendored skill has an `UPSTREAM.md` with its source, commit and licence.
- `CATALOG.md` and the skill table in `README.md` are generated. Change them only with `python3 scripts/kstack.py render`.
- `scripts/kstack.py sync` updates vendored skills from upstream every day and opens one `kstack-sync/` pull request.

Use [project verification](docs/verification.md) for independent reviews, every changed skill directory and performance claims. Run `kstack-check ready` on the final commit before recommending a merge. A feature branch can be shared for review first.

## Make a change

1. Branch from `master`. One problem goes in one pull request.
2. Change the files.
   - **A vendored skill:** do not edit it by hand. Sync overwrites it. Change it upstream, or record a kstack adaptation in its `UPSTREAM.md` so that sync holds it.
   - **A kstack skill:** create or edit `skills/<name>/SKILL.md`. A new skill also needs an entry in `kstack.json` with `"source": "karanmrn/kstack"`.
   - **A new upstream family:** add it to `families` in `kstack.json`, then follow "Maintain this repository" in [INSTALL.md](INSTALL.md).
3. Run `python3 scripts/kstack.py render` when a skill or `kstack.json` changed.
4. Run the tests described in [INSTALL.md](INSTALL.md#maintain-this-repository).
5. Open a pull request. Say what changed, why, and how you checked it.

## Write a kstack skill

- Start the `description` with "Use when". Name the request or the situation that calls for the skill.
- Write for an agent that reads the skill cold, in the middle of a task. Give exact commands and checks, not background.
- Keep the skill general. Do not put one project's paths, people or secrets in it.
- Make every step checkable: say what result proves the step is done.

## Rules

- Keep upstream copyright and licence notices. Do not vendor a skill whose licence does not allow redistribution. List it as link-only.
- Do not commit personal agent setup, private notes, credentials or machine paths.
- Use a plain dash, not an em dash.
- Do not add an agent as a commit co-author.
- Only the maintainer merges pull requests.
