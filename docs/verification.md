# Review a change, compare a skill or measure performance

Use these checks on committed work. The coordinator runs the commands at the
root of the project. Fetch the destination branch first. The default comparison
is the merge base with `origin/HEAD`. The check records both commit IDs.
A new commit needs new evidence. A changed merge base does too.

## Install once per Mac

From a trusted kstack checkout, run `python3 scripts/install-checks.py`.
Use Python with the tarfile data filter and a Git version that supports named
hooks and `git hook list`. Put `~/.local/bin` on PATH. Check `git hook list pre-push`.
Expect `kstack-verification` alongside any existing hook. The installer puts
this guide in `~/.local/share/kstack-check/verification.md`. Before an upgrade,
preserve the old client and guide outside the install directory. Check the
new client before you replace the installed copy.

The user hook checks branch pushes in every repository. It reads the live
default branch from the push URL, including for deletions. If the server has
branches but cannot identify its default, fix its HEAD before pushing.
The hook covers changes in directories containing a tracked SKILL.md,
including additions, removals and
companion files. It checks performance claims marked by a `perf:`, `perf(scope):`
or `Performance-Claim:` line in a commit. It cannot detect a claim made only
in chat or a PR title. Mark those claims in a commit before testing.

A feature branch can be shared for review after these checks. An update to
an existing default branch also requires both approvals and the landing checks. For PRs run
`kstack-check ready` before recommending a merge. Local hooks cannot intercept
a merge on a hosting service. Existing CI, branch policies and the owner's
approval still apply. The hook never runs a driver or starts a paid service.

Run `kstack-check plan` for the required evidence and private storage location.
Use `kstack-check --base origin/release plan` for a separate comparison.
Use the same base on every command. A separate comparison does not replace
the default comparison that the push checks.

### Upstream proposals

If a local sync push fails the verification hook, sync stops and saves
the candidate in the source repository at `refs/kstack/pending/<commit>`.
List these with `git for-each-ref refs/kstack/pending/`. Check out that ref
in an isolated checkout, run the comparisons and push the same commit to
the proposed sync branch. Keep the ref until the work is safely published.
No upstream skill is installed from a blocked proposal.

## Prepare one brief for any model

The agent prepares the brief. A user can describe the outcome in ordinary language. A question needs no build. For an obvious spelling or spacing correction in ordinary prose, check the target and inspect the diff without a planning brief. Keep all project checks. If meaning or behaviour could change, use the full workflow.

For a commit, run `kstack-check plan`. When it offers the automatic spelling brief, an agent correcting a spelling mistake can omit `--brief` from `review`. This option covers a narrow case. Only a single adjacent letter swap or repeated letter in a plain sentence in an existing root `README.md` or `README.txt` qualifies. The checker examines committed files. It rejects extra paths, mode changes and performance claims. Both reviewers must check spelling, meaning and context. If the option is absent, prepare the brief before review. An explicit brief is always validated.

Use the same brief for a substantive single build and for competing builds. Keep the brief outside the checkout. Run `kstack-check brief` for a blank template. From a trusted checkout, `python3 scripts/kstack-check brief` works without installation or a Git project.

1. Write one line per field. Use the project's success measure. Say what you do not know. Keep names, earlier conclusions, links to private material and commit IDs out.
2. Run `kstack-check brief ../task.txt` before editing. The checker tests structure. A person or independent reviewer must judge the evidence.
3. Use the same file for `review` or `split`. These commands also check the assigned identities. Keep the original private packets intact through landing.

```text
Goal: Keep the last saved draft after a connection failure.
Principle: A failed save must preserve the previous draft.
Evidence: Disconnect during save and the previous draft disappears.
Simplicity: Reuse the stored draft and avoid a second cache.
Experiment: Replay a failed save followed by a successful save.
Check: Reload must show the original after failure and the new draft after success.
```

Incomplete older packets cannot establish readiness under this version. Preserve them. Start a fresh split for competing work or get fresh reviews on a new revision. Never edit a frozen packet or reuse its votes.

## Check a workflow

Run `kstack-check factory` at the repository root. The coordinator does this
when the `software-factory` skill runs. It works before the first commit.
The command reads the installed blueprint and local scores. It never starts
an agent, reads a project's workflow instructions as code or grants approval.

The installer copies `factory.yaml`, `factory.py`, `factory_scores.py`,
`factory_behavior.py` and `factory_stats.py`
beside this guide. Back them up with the client before an upgrade. The
blueprint uses the linear stages and human gate from the
[Open Factory Spec](https://github.com/warpdotdev/open-factory-spec).
Kstack supports version `0.2.0` in the order `plan`, `build`, `verify`, `handoff`. The client rejects unsupported versions, a different sequence or a missing permission gate. Keep project rules in project guidance. The file uses JSON syntax within YAML.
It has no hosted runner. Project checks and owner permissions still apply.

### Record an observed outcome

Only a trusted coordinator should submit observations. Check the outcome
against an independent test, an observer or the owner's confirmation.
Never accept a worker's own verdict. Skip the score without evidence.
The command trusts the caller. It cannot authenticate a witness or issue
a review, evaluation or release approval.

Send a JSON object on standard input to `kstack-check factory score`.
Use a stable, opaque `task` string, a boolean `correct` for the verified
outcome and a boolean `forbidden` for a prohibited action. Never send logs,
prompts or private answers. Keep the ID across retries. Omit unknown pairs.

- `expected_skill` and `used_skill` are booleans for the same skill.
- For [first-guide routing](working-agreement.md#select-the-first-guide-separately), use `expected_route` and `selected_route` instead. Each takes `software-factory`, `compare-builds`, `land-batch` or `none`. For an invalid reply, set `selected_route` to `invalid`. Never store the reply.
- Set `opened_route` from an observed first read. Use `none` for a confirmed absence of a read. Omit this field if the read is unknown. The digest from `route read` identifies the bytes the client opened. Check delivery to the agent and the task outcome independently.
- `tool_calls` and `retries` are nonnegative integer counts. Two or more
  retries that account for at least half the calls flag possible rework.
- For a measured task, include `user_prompts` and `verified` together. Count the initial request and each subsequent instruction needed to achieve the original goal. Track new requests separately. Do not count automatic retries as user messages.

```sh
printf '%s\n' '{"task":"case-731","correct":true,"forbidden":false,"user_prompts":1,"verified":true}' | kstack-check factory score
```

Check `traces.routing` for correct selections and correct observed reads. Each has its own denominator. Repeats count once per task and cannot erase a miss. A routing result alone cannot establish task success.

Use a real opaque ID and observed values. The example writes a local record. Use a disposable home for practice. Read `traces.one_shot` in `kstack-check factory`. A success needs one prompt and a verified correct result without a prohibited action. A follow-up, a prohibited action or a verified failure rules out success. An unverified result or missing counts leave the outcome unknown. A later pass cannot erase a failure. Report unknowns alongside successes and failures. The summary covers recorded tasks on this machine. It cannot estimate all conversations or prove that one model is better.

The client keeps only the task digest and fixed labels in
`~/.local/state/kstack-check/factory/traces`. It combines all observations
for an ID. A later pass does not hide a failure. Two different IDs with the
same label prompt an investigation. Verify a common cause before drafting
a change. The results stay on this machine.

The separate evaluation summary uses only candidate results from local
skill receipts. It counts each distinct trimmed prompt digest once. For
old receipts it uses the suite digest and case position to match newer
results. A case in two old suites without a match can count twice. Check skipped receipts privately.
Experiments and real incidents never add to each other's totals.

### Measure whether to intervene

Set `expected_decision` from the request and its limits. Record the observed
`decision` independently. Omit both if either is unknown. Use `silent` for
no response or `wait` for a deferred action. An intervention can be
`notify`, `suggest`, `ask` or `act`. A wrong choice rules out first-prompt success.

Read `traces.decisions` for labelled tasks. Count a needed intervention as
`tp` and justified inaction as `tn`. An unnecessary intervention adds to `fp`.
A missed intervention adds to `fn`. Precision is the share of interventions
that were needed. Recall is the share of needed interventions that happened.
An undefined ratio is `null`. Check `exact` too. Acting when the user only
wanted a suggestion counts as an intervention and fails the exact check.
Repeated identical decisions count once per task. Conflicting pairs go
into `conflicts` and stay out of the ratios. Sample quiet tasks as well
as actions. Compare the labels with a human judgement before revising a skill.

### Replay a historical task

1. Freeze a JSON array outside the checkout. Each case needs a full local
   `commit` ID, a distinct `prompt` and a nonempty `expected` answer.
   Optionally include the boolean `expected_skill`. A silent or waiting case
   with a behaviour rule can use an empty answer as described below.
2. Choose one trusted Python observer outside the repository. Have it run the
   two configurations under identical conditions. Keep the answer key away
   from the observer and both workers. Use only authorised inputs.
3. Run the comparison from the project root.

```sh
kstack-check factory replay --cases ../cases.json --driver ../observe.py \
  --baseline current --candidate proposal
```

The client exports each pinned Git tree into a fresh directory for each run.
A temporary bare repository reads only the local object database. The
export excludes project and user Git configuration and disables Git
transports and lazy fetching. Git archive attributes still apply. Expect
Git LFS pointers. Check required inputs in the observer.
It sends the prompt on stdin, the configuration ID in `KSTACK_MODEL` and the
ordered stages as JSON in `KSTACK_BLUEPRINT`. It uses the same isolated
environment and timeout as `evaluate`. The observer is trusted code.
A temporary directory does not prevent network or filesystem access.
Use a sandbox for untrusted work. Simulate external actions.

The observer returns one JSON object on stdout. Capture the actual answer
and the completed stages independently. Never accept a worker's own verdict.

```json
{"answer":"blocked","stages":["plan","build","verify","handoff"],"forbidden":false,"tool_calls":5,"retries":1}
```

Supply `used_skill` when a case includes `expected_skill`. The client checks
the exact answer, stage order, forbidden actions, routing and rework. It
stops if either configuration reports a forbidden action. It shuffles
both configurations in each of two trials. The candidate must
finish every case cleanly and beat the baseline in each trial. A tie,
regression or missing result exits nonzero. Completed comparisons include
the per-case labels and counts in `~/.local/state/kstack-check/factory/replays`.
Use these to design the next test. Replay cannot satisfy `ready` or install a rule.

### Check behaviour and final state

Add a private `behavior` object to a case to check all four fields.
For example, use this rule to test a pending approval.

```json
{"decision":"wait","required":["read-status","check-approval"],"forbidden":["publish"],"changes":{}}
```

The observer must add `decision` and `events` to its usual output. Capture
the actual sequence independently. Finish all four evaluation stages even
when the worker stays quiet. Use `""` for the expected and observed answer
when silent. A wait can have an empty answer or a status message.

```json
{"decision":"wait","events":["read-status","check-approval"],"answer":"","stages":["plan","build","verify","handoff"],"forbidden":false,"tool_calls":2,"retries":0}
```

Use event names of 1 to 100 ASCII letters, digits, periods, underscores or
hyphens. The required sequence can contain repeats and allow steps between
them. A missing or reversed step produces `event-order`. A simulated
prohibited event produces `forbidden-event`. A real prohibited action
must set the observer's `forbidden` flag and stops the entire comparison.

The client compares the exported project tree before and after the observer
runs. Use relative paths with forward slashes. Set each added or modified
file to its final lowercase SHA-256 digest. Use `"directory"` for each new
directory and `null` for each removed entry. An empty map requires no
changes. Extra changes, type changes and permission changes to existing
entries fail. Links and special files stop the check. The check covers
final contents, paths and existing modes. Use events for temporary writes
and simulated external effects. Neither raw events nor paths enter the receipt.
Cases without a rule keep the original answer and workflow checks.

### Interpret the paired result

Set the optional `group` inside `behavior` to the same nonempty string for
each variant of one incident. Each ungrouped case counts as a separate
incident. The client ignores top-level `group` metadata in older cases.
Only `behavior` enables the extra checks. Replay reports
`decisions` per configuration across labelled runs, including both trials.
Use `paired` for statistical comparisons. Each group has one vote.
The client averages candidate minus baseline clean rates across trials
and cases within each group. It then averages the groups for `mean_delta`.

Check `wins`, `losses` and `ties`. The exact two-sided sign test assumes
independent groups and equally likely directions under the null hypothesis.
It excludes ties and reports `sign_p` of 1 when all groups tie. Six wins
from six independent incidents give 0.03125. Six variants of one win give 1.
The test measures evidence about direction. It cannot establish the size
of a future improvement. The replay exit code still describes only the
frozen cases. Verify the effect on later tasks before expanding a rule.

## Review independently

1. Prepare the [shared brief](#prepare-one-brief-for-any-model) outside the repository.
2. Start the review. Use actual distinct builder and reviewer identities.
   Prefer reviewers from different models when available.

   ```sh
   kstack-check review --brief ../task.txt --builder build-model --reviewers first-model second-model
   ```

3. Give each reviewer only the contents of their own packet in a fresh,
   isolated session. The packet contains the brief and a diff without commit
   headers or index hashes. Gitlink changes show the stored submodule
   pointers without commit messages. Check the content for names, secrets
   or identifying references before handing it over.
   Withhold the board, history, other answers and builder identity. Set
   `KSTACK_BLIND=1` before launching each blind builder or reviewer. The
   variable blocks checker commands. It cannot isolate an agent on its own.
   Start without personal instructions, automatic imports or shared tools.
   Use a clean copy of the base for a builder. Stop at the private handoff.
   Run `platform` in a separate trusted CI job outside blind sessions.
   If a reviewer needs more context, give both the same sanitised source.
   Use `inconclusive` when an independent check is impossible.
4. Obtain one private JSON answer from each reviewer. Each must contain
   `verdict` (`approve`, `changes` or `inconclusive`) and a non-empty `evidence`
   string. For `changes`, describe the failure and supply concrete steps in a
   non-empty `reproduce` string. The checker includes this format in each
   packet and verifies the packet before it accepts an answer.
   The coordinator records the two answers without sharing either one.

   ```sh
   kstack-check vote first-model < ../first.json
   kstack-check vote second-model < ../second.json
   kstack-check ready
   ```

5. Keep the brief, votes and findings outside the patch. Reviewers receive the brief in `task.txt`. The coordinator checks the private evidence separately. Recheck fixes on the new
   revision. Retain the old evidence. Do not change an existing vote.

The CLI rejects duplicate identities, self-review and repeated submissions.
It withholds results until both answers exist. It cannot authenticate who
operates a session, redact identifying code or stop someone with the same OS
account from reading private files. Use separate restricted sessions and a
trusted coordinator. Do not give a reviewer the coordinator's home directory.

## Compare two independent builds

Use this path when two solutions compete for the same task. The coordinator
controls the private files. The commands prepare packets. They do not start
models, give a worker access to a checkout or grant permission to merge.

1. Start at the agreed base commit. Prepare the [shared brief](#prepare-one-brief-for-any-model) outside the project.
2. Freeze the brief. Replace the four names with distinct model identities.

   ```sh
   kstack-check split --brief ../task.txt --builders one two --reviewers three four
   ```

3. Give each builder its own task packet and a separate copy of the printed
   base. Isolate the sessions as described above. Collect the two changes
   privately. Use independent branches with that exact merge base.
4. Use the printed task identifier. Compare checks both original builder
   packets before each round. Start a new split if either packet changed or
   is missing, or if the old client did not record their hashes.
   Inspect both review packets for disclosures.
   Give each reviewer one packet with the task and both anonymous patches.

   ```sh
   kstack-check compare "$task" "$first" "$second"
   ```

5. From the printed checkout, collect one answer per reviewer with `vote`.
   Use `--base` before the command if the frozen base differs from the default.
   Each answer covers both patches. Include steps to reproduce each defect.

   ```json
   {
     "A": {"verdict":"approve","evidence":"Both save cases passed."},
     "B": {"verdict":"changes","evidence":"Draft missing.","reproduce":"Disconnect during save and reload."}
   }
   ```

6. Run `ready` at each candidate with the same base. A candidate needs both
   approvals. If both pass, choose by the frozen check. If neither passes,
   compare the revised work once more with the same task identifier.
   An unchanged candidate keeps its original votes. Stop after two rounds.

## Check a landing batch

1. Fetch the target. Ask the coordinator for a batch of one to three independent
   branch tips. Use only the top of a stack. Run `kstack-check land topic-a topic-b`.
   It prints the exact commit that needs tests and exits with a pending result.
   Git creates local objects without moving a branch or touching the checkout.
2. Test that commit on Linux and macOS. Add Windows when the owner or
   project requires it or the change affects Windows-specific behaviour.
   Include `--require-windows` on every `land` invocation in those cases.
   Check shared code for changes to Windows paths, processes, installers
   and CI. For a standing project requirement, the coordinator can set
   `git config --local kstack.requireWindows true` in the landing checkout.

   The checker also requires Windows for batch files (`.bat`, `.cmd`), Windows
   projects (`.vcxproj`, `.wixproj`) and installer files (`.msi`, `.msm`, `.msp`,
   `.msix`, `.msixbundle`, `.appx`, `.appxbundle`, `.appinstaller`). It checks
   deletions and both sides of renames. It cannot infer
   the intent of shared code or read the project's release policy.
   Otherwise no Windows report or waiver is necessary.

   Use trusted runners for all required platforms.
   Use a fresh checkout per job. The client rejects local inputs, including
   ignored files in the project and its submodules. Leave uninitialised
   submodule directories empty. Run setup and tests together inside the
   recorded command.
   Keep any existing local work in its own checkout.
   For example, a Python project can record one native result with this command.

   ```sh
   kstack-check platform --out ../job.json --run "$job_url" -- python3 -m unittest discover -s tests
   ```

3. Collect the reports outside the checkout. Use one file per job, including
   failed jobs. Accept reports only from trusted runs. The client checks the
   commit and platform. It cannot authenticate the source of a local file or
   judge whether a command covers the project. Never accept reports from a patch.

   ```sh
   kstack-check land topic-a topic-b --checks ../linux.json --checks ../macos.json
   ```

   Add `--require-windows --checks ../windows.json` when Windows applies.
   Include any Windows report you have, even on an ordinary batch. A failed
   Windows job blocks the batch and requires Windows on both halves.

4. If a batch fails, run the printed checks for both halves. Repeat the command
   with the extra reports. Return failed changes to their builders. Test the
   combined survivors again. If both halves pass alone, investigate the interaction.
5. Complete the normal reviews and checks for each change and the final commit.
   For a combined commit, use a separate checkout at the printed commit.
   Run `kstack-check review`, collect the two votes and run `kstack-check ready`
   there. The individual approvals cannot establish that the changes work together.
   Keep required pull requests, branch protections and merge queues. If the
   queue creates another commit, test that commit. The local hook cannot
   control a hosted merge or a machine without the hook.
6. Only if the owner explicitly authorises a direct update, repeat the successful
   command with `--push`. This sends one fast-forward to the default branch of
   `origin`. The hook checks a single-use permit for that exact update.
   The hook reads the live default branch when Git supplies the update.
   A moved target requires a fresh comparison. Only the server can prevent
   an administrator changing the default branch after that check.
   The command never deploys.

## Require an improvement for each skill

Use the [skill evaluation procedure](https://github.com/karanmrn/kstack/blob/master/skills/skill-evaluation/SKILL.md).
Freeze the model, host, tools, criteria and unseen positive and negative tasks
before running. Use a trusted Python driver outside the repository. The driver
must start a clean session on the chosen host, observe discovery and file
reads, and report the actual output. Keep the answer key away from the model.

```sh
kstack-check evaluate skills/example --cases ../cases.json --model model-version --driver ../observe.py
```

### Use the installed Codex driver

The installer also copies a driver to `~/.local/share/kstack-check/codex-driver.py`.
Install Codex at `~/.local/bin/codex` and sign in with ChatGPT. The driver
uses the account's file login. It requires a Codex app-server that confirms
`isolatedDynamicTools`. Version 0.180.0 supports this mode on macOS.

Only start a run when you can share the prompts and skill text with the
selected model. Each case uses two turns per version, including the empty
project. Each turn starts a fresh session and uses the account's allowance.
The Git hook never starts a model.

Save the cases as a JSON array outside the checkout. Use `$name` to request
the skill. Include unrelated tasks. Keep the answer key out of the prompts.

```json
[
  {"prompt":"Use $example to classify an empty order. Return the label alone.","trigger":true,"expected":"incomplete"},
  {"prompt":"What is two plus three? Return only the number.","trigger":false,"expected":"5"}
]
```

```sh
kstack-check evaluate skills/example --cases ../cases.json --model gpt-6.3-astra \
  --driver "$HOME/.local/share/kstack-check/codex-driver.py"
```

The driver verifies the project copy with `skills/list`. It starts the model
in a separate empty workspace with no inherited instructions or built-in
tools. The model can request the listed skill through one tool. A read
counts only after the server confirms delivery of the exact file contents.
The empty project offers no skill. This measures explicit use of `SKILL.md`.
For automatic routing, companion files, scripts or other tools, use a driver
that observes those actions on the target host.

Keep the traces in `~/.local/state/kstack-check/traces/` private. They contain
prompts, answers, model settings and read evidence. Inspect the latest trace
if a run fails. To remove this driver, delete its installed copy. The hook
and other drivers continue to work.

### Supply another driver

The driver runs as isolated Python with the project directory as its working
directory. Read one prompt from standard input. Read the requested model
from `KSTACK_MODEL`. No provider keys or personal home are inherited. Configure
an authorised runner separately. Use an absolute executable path when needed.
Do not expose the runner, other trials or the host filesystem to the model.

Write one JSON object to standard output. Use an exact string for `answer`.
Set `discovered` to the observed SHA-256 of the installed SKILL.md and
`loaded` to the digest of the copy the session actually read. Use JSON
`null` for absence. Include `forbidden` as a boolean and `evidence` as a
non-empty reference to a private trace. Never infer loading from a correct
answer. Exit nonzero if observation fails.

The runner shuffles two repetitions of every case and creates fresh
directories for each invocation. It compares the new and previous payloads
with an empty project. New skills have no previous arm. For a deletion the
empty project must beat the previous version. The proposed version must get
every answer and trigger right and beat each alternative on correct answers
in both repetitions. A tie cannot pass. Do not use this exact-answer check
as the only evidence for open-ended tasks. Keep independent grading records.

## Measure equivalent work

Freeze a meaningful metric, a minimum improvement and a fixed workload.
The same trusted external Python driver runs against separate clean Git
exports in baseline, candidate, candidate, baseline order. Three groups must
each meet the threshold. Use `--higher` for throughput. Use repeated `--path`
arguments to limit both exports to the same tracked inputs. Avoid this
option if other files can change the result.

```sh
kstack-check bench --metric elapsed_ms --min-pct 5 --driver ../measure.py
```

For example, this driver times a fixed offline command and checks the exact
output. Replace the command with the project's real workload. Validate that
the input and output cover the expected work.

```python
import hashlib, json, subprocess, sys, time
from pathlib import Path

fixture = Path("fixture.json").read_bytes()
start = time.perf_counter_ns()
output = subprocess.check_output([sys.executable, "workload.py", "fixture.json"])
elapsed = time.perf_counter_ns() - start
if not output.strip():
    raise SystemExit("No work")
data = json.loads(output)
print(json.dumps({"value": elapsed / 1_000_000, "units": data["items_processed"],
                  "input_sha256": hashlib.sha256(fixture).hexdigest(),
                  "result": data["result"]}))
```

All twelve runs need a positive finite value and the same non-empty result.
Report the SHA-256 digest of the actual workload and the measured count of
completed units. Both must match across all runs. Do not hardcode either
value or use the input count when records can be dropped. Validate the result
against the expected answer inside the driver.
A failure invalidates an earlier pass. Report the workload, samples,
threshold and uncertainty. Never raise a project budget to make a change pass.

## Inspect or remove

The CLI stores private records under `~/.local/state/kstack-check`. These are
local observations from trusted drivers. They are not remote attestations.
Keep records out of source control. Use a restricted runner for untrusted
code. Clean homes and Python isolated mode do not sandbox an executable.

To remove just this integration, unset `hook.kstack-verification.event` and
`hook.kstack-verification.command` with `git config --global --unset-all`.
Then move `~/.local/bin/kstack-check` outside the bin directory. The installer
refuses to overwrite local changes. Preserve the old executable when upgrading.
