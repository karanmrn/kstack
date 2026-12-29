# Contribute to kstack

Start a branch from `master`. Keep each pull request to one change.

For a skill, show what a fresh agent did on a real task and one negative case.
Before inclusion, provide licence evidence and the results of a clean install.
See the [trial results](docs/results.md) for examples of what a limited pass means.

Run the [project verification checks](docs/verification.md) on the commit you intend to submit. Keep private votes and evaluation traces outside the checkout. Include the result and any missing evidence in the PR.

## Add or change a skill

- **Original skill.** Copy the [skill template](docs/skill-template.md) into `skills/<name>/SKILL.md`.
  Match the frontmatter name to the folder. Start the description with `Use when`.
  Add an entry to `skills` in [kstack.json](kstack.json).
  Check that you can contribute the work under the [MIT licence](LICENSE).
- **Upstream skill.** Link to the source and licence at the exact upstream commit.
  Preserve copyright and licence notices in the copy and record its origin in `UPSTREAM.md`.
  If the licence does not permit redistribution, submit a link only.
  Follow [the maintenance steps](INSTALL.md#maintain-this-repository) for new families and optional skills.
  Send changes upstream or record local adaptations in `UPSTREAM.md` so daily sync preserves them.

Use this entry for an original skill. Replace both occurrences of `<name>`.

```json
{"name": "<name>", "source": "karanmrn/kstack", "path": "skills/<name>"}
```

## Check a clean install

Test the proposed checkout in an empty project. This example installs one core skill for Codex.
Run it from the repository root. Replace `ci-failure-attribution` with your skill name.

```sh
repo=$(pwd -P)
name=ci-failure-attribution
trial=$(mktemp -d) && (
  cd "$trial" &&
  npx --yes skills add "$repo" --skill "$name" --agent codex -y &&
  diff -r "$repo/skills/$name" ".agents/skills/$name"
)
```

Expect one installed skill and no differences. For an optional skill, use the [optional installer](INSTALL.md#optional-skills) with a temporary home instead.
Check the installed files and licence against the pinned source.

## Test the behaviour

1. Start a fresh agent in the test project. Check which copy it loaded. Record any required companion skills.
2. Give it a small real task. Compare the observed outcome with the promise in `SKILL.md`.
3. Start another fresh session for one negative case. For example, omit the base revision from a CI comparison.
   Expect an unknown verdict if the agent cannot run the base.
4. Record the prompt, command, model, expected result, and actual evidence for each case.
   Report failures, retries, and preview limits. If you cannot identify the loaded copy, mark the result unconfirmed.

Test executable code directly. For instructions, judge the agent's actions and output. A test that checks for a phrase cannot establish behaviour.

## Submit the change

1. After changes to a skill or `kstack.json`, run `python3 scripts/kstack.py render`.
   Include the generated changes. Never edit the generated tables by hand.
2. Run `python3 -m unittest discover -s tests` and `sh scripts/test-all.sh`.
   See [test requirements](INSTALL.md#maintain-this-repository) for the tools and versions.
3. Open a pull request against `master`. Explain the problem and the change.
   Include the check results and the [evidence for the skill](docs/skill-template.md#pull-request-evidence).
   Remove secrets, private paths, and personal session data. Only the maintainer merges pull requests.

## Replay a decision

For the `decide` profile, give a fresh session one [case](tests/fixtures/decide/cases.json) at a time with its named skill.
Ask for a yes or no answer to the question and a reason. Keep the [labels](tests/fixtures/decide/labels.json) out of its workspace.
Record yes as `{"id":"d1","selected":true}` and no as `false` in an array of answers.
Run `python3 scripts/score-routing.py tests/fixtures/decide/labels.json answers.json`.
Check the reasons separately. A correct guess can hide an invented fact.
These cases check explicit requests. Use unseen cases and a no-skill comparison before claiming an improvement.

When testing a project principle, reserve some decisions before reading the history to draft it.
Include accepted changes, rejected changes and exceptions. Give each session only the information available at decision time.
Compare the advice with the owner's recorded decision and reason. Record misses and ties.
Once you use a case to revise the principle, choose a fresh case for the next evaluation.
Agreement measures judgement. It grants no new permissions.
