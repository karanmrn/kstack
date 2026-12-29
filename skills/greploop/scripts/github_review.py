#!/usr/bin/env python3
"""Trigger and wait for a Greptile review of one GitHub PR revision."""

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path


DEFAULT_BOTS = ("greptile-apps[bot]", "greptile-apps-staging[bot]")
STUCK_CHECK_SECONDS = 1800
# A blocked notice can appear moments before a real review starts, so it has to hold this long.
BLOCKED_GRACE_SECONDS = 60
# A working Greptile reacts to the trigger or starts a check within seconds. Out of credits, it often does nothing at all.
SILENCE_SECONDS = 180
BLOCKED_NOTICE = re.compile(
    r"(?:(?:you are |you're )?out of (?:review )?credits|(?:no|insufficient) (?:review )?credits(?: remaining)?|"
    r"billing (?:issue|problem|error|failure|failed|is (?:disabled|overdue))|"
    r"(?:your )?trial (?:has )?(?:ended|expired))[.!]?", re.I,
)


class ReviewError(RuntimeError):
    status = "error"


class ReviewBlocked(ReviewError):
    """Greptile said it will not review. Waiting or triggering again cannot help."""
    status = "blocked"


class NoResponse(ReviewBlocked):
    """Greptile never noticed the trigger."""
    status = "no_response"


class Incomplete(ReviewError):
    """The available evidence does not establish a response or silence."""
    status = "incomplete"


class StillReviewing(ReviewError):
    """The time limit passed while a review was still running. The attempt is still good."""
    status = "still_reviewing"


def confidence(body):
    lines = []
    fence = None
    for line in body.splitlines():
        marker = re.match(r"^\s*(`{3,}|~{3,})", line)
        if marker:
            if fence is None:
                fence = marker[1]
            elif marker[1][0] == fence[0] and len(marker[1]) >= len(fence):
                fence = None
        elif fence is None:
            lines.append(line)
    text = re.sub(r"</?(?:h[1-6]|p|div)\b[^>]*>", "\n", "\n".join(lines))
    text = re.sub(r"<[^>]+>", " ", text).replace("*", "").replace("#", "").replace("_", "")
    scores = set(re.findall(r"^\s*confidence(?:\s+score)?\s*:?\s*([0-5])\s*/\s*5\s*$", text, re.I | re.M))
    return int(scores.pop()) if len(scores) == 1 else None


def reviewed_commit(body):
    match = re.search(r"last reviewed commit:[^\n]*?/commit/([0-9a-f]{40})\b", body, re.I)
    return match[1].lower() if match else None


def checks_since_trigger(attempt, checks):
    triggered = attempt["triggered_at"]
    current_head = attempt["head"]
    old_checks = {str(item["id"]): item for item in attempt["checks"]}
    fresh_checks = []
    for check in checks:
        if "greptile" not in check.get("name", "").lower():
            continue
        if check.get("head_sha") != current_head:
            continue
        old = old_checks.get(str(check["id"]))
        started = check.get("started_at") or ""
        if started < triggered:
            continue
        if old and started == old.get("started_at"):
            continue
        fresh_checks.append(check)
    return fresh_checks


def too_many_files(body):
    return "too many files changed" in body.lower()


def changed_since_trigger(attempt, items, collection, timestamp):
    previous = {item["id"]: item for item in attempt[collection]}
    for item in items:
        if (item.get("user") or {}).get("login") not in attempt["bots"]:
            continue
        if (item.get(timestamp) or "") <= attempt["triggered_at"]:
            continue
        old = previous.get(item["id"])
        if old:
            body, original = item.get("body") or "", old.get("body") or ""
            if body == original:
                continue
            # Edits must change the score, the skip decision or the revision.
            if collection == "reviews" or reviewed_commit(body) == reviewed_commit(original):
                if too_many_files(body) and too_many_files(original):
                    continue
                score = confidence(body)
                if score is not None and score == confidence(original):
                    continue
        yield item


def evaluate(attempt, current_head, checks, comments, reviews):
    """Return a fresh scored review, or a reason to keep waiting."""
    if current_head != attempt["head"]:
        raise ReviewError("PR head changed; start a new attempt for the new revision")
    triggered = attempt["triggered_at"]
    fresh_checks = checks_since_trigger(attempt, checks)

    # Only the latest check can establish an account block. Successful reviews
    # can discuss billing in their summary without reporting an account issue.
    latest = max(fresh_checks, key=lambda item: (item["started_at"], item["id"]), default=None)
    conclusion = latest.get("conclusion") if latest else None
    account = None
    if latest:
        if latest.get("status") != "completed":
            return {"status": "pending", "reason": "fresh check is still running"}
        if conclusion not in ("success", "failure", "neutral"):
            raise ReviewError(f"fresh check did not finish a review: {conclusion}")
        if conclusion == "neutral":
            output = latest.get("output") or {}
            # Contradictory text cannot establish a block or invalidate a fresh score.
            fields = [(output.get(field) or "").strip() for field in ("title", "summary", "text")]
            notices = [field for field in fields if field]
            if notices and all(BLOCKED_NOTICE.fullmatch(value) for value in notices):
                account = {"status": "blocked", "reason": notices[0],
                           "notice": (latest["id"], latest["started_at"], tuple(fields))}

    def fresh(timestamp):
        # GitHub timestamps have second precision. A score can be emitted
        # in the check's first second, but must still postdate the trigger.
        return timestamp > triggered and (not latest or timestamp >= latest["started_at"])

    candidates = []
    for review in changed_since_trigger(attempt, reviews, "reviews", "submitted_at"):
        if review.get("commit_id") != current_head or not fresh(review["submitted_at"]):
            continue
        if confidence(review.get("body") or "") is not None:
            candidates.append((review["submitted_at"], "review", review))

    skipped_notice = False
    for comment in changed_since_trigger(attempt, comments, "comments", "updated_at"):
        body = comment.get("body") or ""
        commit = reviewed_commit(body)
        if commit not in (None, current_head):
            continue
        score = confidence(body)
        if too_many_files(body):
            skipped_notice = skipped_notice or score is None
            continue
        # Only scores need both a current revision marker and check-start cutoff.
        if score is None or commit != current_head or not fresh(comment["updated_at"]):
            continue
        candidates.append((comment["updated_at"], "comment", comment))

    if account:
        return account
    if not candidates:
        if conclusion == "failure":
            return {"status": "pending", "reason": "latest check failed without a fresh score for this head"}
        # On the alternate route, an auto-review notice can precede the requested review.
        if skipped_notice and attempt.get("trigger") == "@greptile":
            raise ReviewError("Greptile skipped the review: too many files changed; start a new attempt with --trigger @greptile-apps")
        return {"status": "pending", "reason": "no fresh scored review tied to the current head"}
    updated, kind, result = max(candidates, key=lambda item: (item[0], item[2]["id"]))
    return {
        "status": "review_ready", "head": current_head,
        "score": confidence(result["body"]), "source": kind,
        "source_id": result["id"], "updated_at": updated,
        "body": result["body"], "url": result.get("html_url"),
        "check_id": latest["id"] if latest else None, "check_conclusion": conclusion,
    }


def answered(attempt, snapshot):
    """Ignore old activity and replies explicitly tied to a different revision."""
    if checks_since_trigger(attempt, snapshot["checks"]):
        return True
    reviews = changed_since_trigger(attempt, snapshot["reviews"], "reviews", "submitted_at")
    if any(review.get("commit_id") == attempt["head"] for review in reviews):
        return True
    comments = changed_since_trigger(attempt, snapshot["comments"], "comments", "updated_at")
    return any(reviewed_commit(comment.get("body") or "") in (None, attempt["head"]) for comment in comments)


class GitHub:
    def command(self, *args):
        result = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=30)
        if result.returncode:
            raise ReviewError(result.stderr.strip() or "gh command failed")
        return json.loads(result.stdout)

    def pages(self, endpoint, key=None):
        pages = self.command("api", "--paginate", "--slurp", endpoint)
        return [item for page in pages for item in (page[key] if key else page)]

    def head(self, repo, pr):
        return self.command("api", f"repos/{repo}/pulls/{pr}")["head"]["sha"]

    def reacted(self, repo, comment_id, bots):
        reactions = self.pages(f"repos/{repo}/issues/comments/{comment_id}/reactions?per_page=100")
        return any((reaction.get("user") or {}).get("login") in bots for reaction in reactions)

    def snapshot(self, repo, pr, head):
        return {
            "checks": self.pages(f"repos/{repo}/commits/{head}/check-runs?per_page=100&filter=all", "check_runs"),
            "comments": self.pages(f"repos/{repo}/issues/{pr}/comments?per_page=100"),
            "reviews": self.pages(f"repos/{repo}/pulls/{pr}/reviews?per_page=100"),
        }


def utc_now():
    return datetime.now(timezone.utc)


def started_before(check, cutoff):
    started = check.get("started_at")
    return bool(started) and datetime.fromisoformat(started.replace("Z", "+00:00")) < cutoff


def start(github, repo, pr, trigger, output, bots, stuck_after=STUCK_CHECK_SECONDS, ignored_checks=(), now=utc_now):
    # Reserve the path before posting so rerunning a command cannot post twice.
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x") as stream:
        json.dump({"status": "preparing", "repo": repo, "pr": pr}, stream)
    try:
        head = github.head(repo, pr)
        snapshot = github.snapshot(repo, pr, head)
        cutoff = now() - timedelta(seconds=stuck_after)
        running = [
            check for check in snapshot["checks"]
            if "greptile" in check.get("name", "").lower()
            and check.get("status") != "completed"
            and check["id"] not in ignored_checks
            and not started_before(check, cutoff)
        ]
        if running:
            check_id = running[0]["id"]
            # GitHub allows a null start time, and check runs have no creation time to age them by.
            raise ReviewError(
                f"Greptile check {check_id} is already running; let it finish before starting another. "
                f"Checks running longer than {stuck_after}s are treated as stuck. "
                f"If this check has no start time and is confirmed stuck, pass --ignore-check {check_id}."
            )
        if github.head(repo, pr) != head:
            raise ReviewError("PR head changed before the trigger")
    except BaseException:
        # Only release the reservation before posting the trigger.
        output.unlink()
        raise
    comment = github.command(
        "api", f"repos/{repo}/issues/{pr}/comments", "--method", "POST",
        "-f", f"body={trigger} review",
    )
    attempt = {
        "status": "triggered", "repo": repo, "pr": pr, "head": head, "trigger": trigger,
        "trigger_id": comment["id"], "triggered_at": comment["created_at"],
        "bots": list(bots), **snapshot,
    }
    output.write_text(json.dumps(attempt, indent=2) + "\n")
    return {key: value for key, value in attempt.items() if key not in snapshot}


def wait_for_review(github, attempt, timeout, interval, clock=time.monotonic, sleep=time.sleep):
    if attempt.get("status") != "triggered":
        raise ReviewError("attempt has no confirmed trigger; inspect the PR before retrying")
    started = clock()
    deadline = started + timeout
    blocked_since = None
    blocked_notice = None
    alive = False
    while True:
        head = github.head(attempt["repo"], attempt["pr"])
        if head != attempt["head"]:
            raise ReviewError("PR head changed; start a new attempt for the new revision")
        snapshot = github.snapshot(attempt["repo"], attempt["pr"], head)
        result = evaluate(attempt, github.head(attempt["repo"], attempt["pr"]), **snapshot)
        if result["status"] == "review_ready":
            return result
        alive = alive or answered(attempt, snapshot)
        if not alive and "trigger_id" in attempt and clock() - started >= SILENCE_SECONDS:
            try:
                alive = github.reacted(attempt["repo"], attempt["trigger_id"], attempt["bots"])
            except (ReviewError, subprocess.TimeoutExpired):
                raise Incomplete("Could not verify reactions. Check access and resume this attempt.")
            # Read all sources again at the silence boundary. New checks and
            # feedback can arrive while GitHub paginates trigger reactions.
            snapshot = github.snapshot(attempt["repo"], attempt["pr"], head)
            result = evaluate(attempt, github.head(attempt["repo"], attempt["pr"]), **snapshot)
            if result["status"] == "review_ready":
                return result
            alive = alive or answered(attempt, snapshot)
            if not alive:
                raise NoResponse(
                    f"Greptile has not reacted to the trigger after {SILENCE_SECONDS // 60} minutes, and it normally does within seconds. "
                    "It is probably out of credits or not installed. Do not wait or trigger again; use another reviewer.")
        if result["status"] != "blocked":
            blocked_notice = blocked_since = None
        elif result["notice"] != blocked_notice:
            blocked_notice, blocked_since = result["notice"], clock()
        elif clock() - blocked_since >= BLOCKED_GRACE_SECONDS:
            raise ReviewBlocked(f"Greptile will not review this PR: {result['reason']} Do not wait or trigger again; use another reviewer.")
        remaining = deadline - clock()
        if remaining <= 0:
            if result["reason"] == "fresh check is still running":
                raise StillReviewing(f"Greptile is still reviewing after {timeout}s. Run the same wait command again; this attempt is still valid.")
            if result["status"] == "blocked":
                raise Incomplete("account notice unconfirmed: run a single wait with --timeout 600 to observe it for 60 seconds")
            if not alive:
                raise Incomplete("Acknowledgement unconfirmed. Check the trigger and allow one full 180-second wait.")
            raise ReviewError(f"review timed out: {result['reason']}")
        sleep(min(interval, remaining))


def positive(value):
    number = int(value)
    if number <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    begin = commands.add_parser("start", help="snapshot state and post one review trigger")
    begin.add_argument("--repo", required=True, help="owner/repository")
    begin.add_argument("--pr", type=positive, required=True)
    begin.add_argument("--trigger", choices=("@greptile", "@greptile-apps"), default="@greptile")
    begin.add_argument("--output", type=Path, required=True)
    begin.add_argument("--bot", action="append", help="exact trusted login; repeat for multiple bots")
    begin.add_argument("--stuck-after", type=positive, default=STUCK_CHECK_SECONDS,
                       help="seconds after which a running Greptile check no longer blocks a new trigger")
    begin.add_argument("--ignore-check", type=positive, action="append", default=[],
                       help="check run ID confirmed stuck; repeat for several")
    wait = commands.add_parser("wait", help="read results without posting another trigger")
    wait.add_argument("attempt", type=Path)
    wait.add_argument("--timeout", type=positive, default=600)
    wait.add_argument("--interval", type=positive, default=10)
    args = parser.parse_args()
    github = GitHub()
    try:
        if args.command == "start":
            result = start(
                github, args.repo, args.pr, args.trigger, args.output, args.bot or DEFAULT_BOTS,
                args.stuck_after, args.ignore_check,
            )
        else:
            result = wait_for_review(github, json.loads(args.attempt.read_text()), args.timeout, args.interval)
        print(json.dumps(result, indent=2))
        return 0
    except (ReviewError, OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(json.dumps({"status": getattr(error, "status", "error"), "message": str(error)}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
