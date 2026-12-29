# Review a change, compare a skill or measure performance

Use these checks on committed work. The coordinator runs the commands at the
root of the project. Fetch the destination branch first. The default comparison
is the merge base with `origin/HEAD`. The check records both commit IDs.
A new commit needs new evidence. A changed merge base does too.

## Install once per Mac

From a trusted kstack checkout, run `python3 scripts/install-checks.py`.
Use Python with the tarfile data filter and a Git version that supports named
hooks and `git hook list`. Put `~/.local/bin` on PATH. Check `git hook list pre-push`.
Expect `kstack-verification` alongside any existing hook.

The user hook checks branch pushes in every repository. It covers changes in
directories containing a tracked SKILL.md, including additions, removals and
companion files. It checks performance claims marked by a `perf:`, `perf(scope):`
or `Performance-Claim:` line in a commit. It cannot detect a claim made only
in chat or a PR title. Mark those claims in a commit before testing.

A feature branch can be shared for review after these checks. A direct
update of the default branch also requires both approvals. For PRs run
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

## Review independently

1. Write a neutral task and acceptance criteria outside the repository.
   Omit identities, proposed conclusions and links to discussions.
2. Start the review. Use actual distinct builder and reviewer identities.
   Prefer reviewers from different models when available.

   ```sh
   kstack-check review --brief ../brief.txt --builder build-model --reviewers first-model second-model
   ```

3. Give each reviewer only the contents of their own packet in a fresh,
   isolated session. The packet contains the brief and a diff without commit
   headers or index hashes. Check for names or secrets in the content itself.
   Withhold the board, history, other answers and builder identity. Set
   `KSTACK_BLIND=1` before starting a session using the shared board client.
   If a reviewer needs more context, give both the same sanitised source.
   Use `inconclusive` when an independent check is impossible.
4. Obtain one private JSON answer from each reviewer. Each must contain
   `verdict` (`approve`, `changes` or `inconclusive`) and a non-empty `evidence`
   string. Include an observable failure and how to reproduce it for a block.
   The coordinator records the two answers without sharing either one.

   ```sh
   kstack-check vote first-model < ../first.json
   kstack-check vote second-model < ../second.json
   kstack-check ready
   ```

5. Keep findings in a private handoff, even after the pair is complete. Recheck fixes on the new
   revision. Retain the old evidence. Do not change an existing vote.

The CLI rejects duplicate identities, self-review and repeated submissions.
It withholds results until both answers exist. It cannot authenticate who
operates a session, redact identifying code or stop someone with the same OS
account from reading private files. Use separate restricted sessions and a
trusted coordinator. Do not give a reviewer the coordinator's home directory.

## Require an improvement for each skill

Use the [skill evaluation procedure](../skills/skill-evaluation/SKILL.md).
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
