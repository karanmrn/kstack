---
name: babysit-pr
description: Monitor a pull request through review and CI. Use when the user asks to monitor, watch, or babysit a PR.
---

# Babysit PR

## Waiting

Never write your own polling or `sleep` loop. Use one watcher per PR:

- **In T3 Code:** Handle current checks and comments first, then call
  `watch_pull_request` and end your turn. Call `unwatch_pull_request` before
  handing off, blocking, or asking the user a question.
- **Outside T3 Code:** Run `scripts/pr-wait <pr> [--repo owner/name] [--until ready|green|any-change] [--allow-skipped] [--since ISO-8601-time --reviewer greptile|macroscope]`
  from this skill's directory (exit 0 = condition met or merged, 1 = needs
  action, 2 = bad input). `ready` also requires a Greptile or Macroscope review
  of the head, no unresolved threads, and a `CLEAN` merge state. `green` checks
  only required checks.

`pr-wait` stops on skipped required checks unless `--allow-skipped` is set, on
unknown check states, and in `ready` mode on a failed Greptile or Macroscope
check or a current change request from either bot. It reports when no CI
appears within 60 seconds on a head. Before requesting a review rerun, record
the current UTC time, then restart the watcher with `--since` and `--reviewer`.

If a wake needs no action, end your turn silently (never post "still waiting").
If watching fails on GitHub rate limits, check
`gh api rate_limit --jq .resources.graphql` and use REST endpoints
(`gh api repos/<owner>/<repo>/pulls/<n>` and `.../commits/<sha>/check-runs`)
when GraphQL is low.

## Readiness evidence

A wake or a `green` result is not readiness. Before reporting ready or merging:

- Require a trusted Greptile or Macroscope review on the full current head SHA,
  or a trusted summary naming the full 40-character head SHA as its reviewed
  revision. Reject abbreviated or conflicting revisions. Trust only Bot
  accounts `greptile[bot]`, `greptile-apps[bot]`, or `macroscope[bot]`. Read
  every summary, including each summary URL `pr-wait` prints.
- For a requested rerun, require evidence from that reviewer newer than the
  recorded trigger time.
- Dismissed reviews do not prove readiness. CodeRabbit reviews are advisory,
  but a required CodeRabbit check still gates readiness.
- Read every page of unresolved review threads. A missing page prevents
  readiness.
- Require merge state `CLEAN` and reject every other state. Recheck the head
  before reporting readiness.

## Reviews and CI

- Check current checks. Reassess every unresolved finding against the current
  code, regardless of age. Verify every bot finding against the code before
  changing anything, and separate real breaks from CI flakes.
- Read `.macroscope/check-run-agents/*.md` if present before replying to
  Macroscope findings.
- CodeRabbit is advisory: fix real bugs it catches, but never wait for it or
  hold a merge on it.
- Dismiss false positives or low-value asks with a written reason and resolve
  the thread (`leaving-pr-comments`).
- Keep the PR small: prove each fix, keep a permanent test only if it clears
  the repo's testing bar, and prefer deleting or narrowing code. If review
  fixes start growing the PR meaningfully, stop immediately and check with the
  user.

## Base branch and merge

- Run `git fetch` and check `main` before calling the PR ready or merging
  (`watch_pull_request` alerts on conflicts, not `BEHIND`). Rebase if `BEHIND`,
  `DIRTY`, or if new base commits touch this PR's files.
- If another PR makes this one obsolete, unwatch, report it, and ask before
  closing unless closure was authorized.
- Merge only if explicitly requested and the readiness evidence passes;
  otherwise unwatch and report that the PR is ready only after that evidence
  passes.
