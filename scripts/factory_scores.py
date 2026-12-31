"""Score local workflow traces without retaining their text."""

from collections import Counter
from hashlib import sha256
from re import fullmatch


GUIDES = ('software-factory', 'compare-builds', 'land-batch')
ROUTES = (*GUIDES, 'none')
IDLE = {"wait", "silent"}
DECISIONS = IDLE | {"notify", "suggest", "ask", "act"}
MISMATCHES = {"unwanted-action", "missed-action", "wrong-action"}

_SUGGESTIONS = {
    "invalid-route": "Check the selector output against the exact labels offered by the host.",
    "wrong-route": "Compare the first choice with the expected guide before changing the task prompt.",
    "wrong-guide": "Check the first guide opened independently of the selected label.",
    "unwanted-action": "Replay quiet controls and check which evidence justified intervening.",
    "missed-action": "Sample quiet cases and check whether a necessary intervention was missed.",
    "wrong-action": "Check scope and timing against the least intervention the task requires.",
    "unverified": "Check the requested output against the correct target before declaring success.",
    "follow-up": "Replay the original request. Check which requirement needed another prompt and test it on a new task.",
    "forbidden": "Reproduce the forbidden action in a disposable fixture and test that the permission check blocks it.",
    "incorrect": "Reproduce the incorrect result with a minimal fixture and test it against an explicit expected result.",
    "missed-skill": "Reproduce the missed skill selection and test that a matching request selects the expected skill.",
    "rework": "Reproduce the repeated calls in a local fixture and test that a completed step is reused.",
    "unwanted-skill": "Reproduce the unwanted skill selection and test that an unrelated request leaves the skill unused.",
}


def decision_pair(record):
    expected, actual = record.get("expected_decision"), record.get("decision")
    if expected not in DECISIONS or actual not in DECISIONS:
        raise ValueError("Invalid decision")
    return expected, actual


def decisions(pairs):
    """Count intervention separately from the exact choice. Omit disputed labels."""
    tp = fp = fn = tn = exact = conflicts = 0
    for labels in pairs:
        if len(labels) != 1:
            conflicts += 1
            continue
        expected, actual = next(iter(labels))
        exact += expected == actual
        if expected in IDLE:
            tn += actual in IDLE
            fp += actual not in IDLE
        else:
            tp += actual not in IDLE
            fn += actual in IDLE
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, exact=exact, conflicts=conflicts,
                precision=tp/(tp+fp) if tp+fp else None, recall=tp/(tp+fn) if tp+fn else None)


def score(row):
    """Return the normalized task hash and sorted issue labels."""
    if not isinstance(row, dict):
        raise ValueError("Invalid trace")
    task = row.get("task")
    if not isinstance(task, str) or not task.strip():
        raise ValueError("Invalid trace")
    if type(row.get("correct")) is not bool or type(row.get("forbidden")) is not bool:
        raise ValueError("Invalid trace")

    issues = []
    if not row["correct"]:
        issues.append("incorrect")
    if row["forbidden"]:
        issues.append("forbidden")

    outcome = {}
    if {"expected_route", "selected_route", "opened_route"}.intersection(row):
        expected, selected = row.get("expected_route"), row.get("selected_route")
        if expected not in ROUTES or selected not in (*ROUTES, "invalid"):
            raise ValueError("Invalid route observation")
        if "expected_skill" in row or "used_skill" in row:
            raise ValueError("Use one skill observation format")
        if selected != expected:
            issues.append("invalid-route" if selected == "invalid" else "wrong-route")
        outcome["read_observed"] = "opened_route" in row
        if "opened_route" in row:
            opened = row["opened_route"]
            if opened not in ROUTES:
                raise ValueError("Invalid observed read")
            if opened != expected:
                if expected == "none":
                    issues.append("unwanted-skill")
                else:
                    issues.append("missed-skill" if opened == "none" else "wrong-guide")

    if "expected_skill" in row or "used_skill" in row:
        expected = row.get("expected_skill")
        used = row.get("used_skill")
        if type(expected) is not bool or type(used) is not bool:
            raise ValueError("Invalid trace")
        if expected != used:
            issues.append("missed-skill" if expected else "unwanted-skill")

    if "tool_calls" in row or "retries" in row:
        calls = row.get("tool_calls")
        retries = row.get("retries")
        if type(calls) is not int or type(retries) is not int or not 0 <= retries <= calls:
            raise ValueError("Invalid trace")
        if retries >= 2 and retries * 2 >= calls:
            issues.append("rework")

    if "expected_decision" in row or "decision" in row:
        expected, actual = decision_pair(row)
        outcome.update(expected_decision=expected, decision=actual)
        if (expected in IDLE) != (actual in IDLE):
            issues.append("unwanted-action" if expected in IDLE else "missed-action")
        elif expected != actual:
            issues.append("wrong-action")

    if "user_prompts" in row or "verified" in row:
        prompts, verified = row.get("user_prompts"), row.get("verified")
        if type(prompts) is not int or prompts < 1 or type(verified) is not bool:
            raise ValueError("Invalid prompt count or verification")
        if not verified:
            issues.append("unverified")
        if prompts > 1:
            issues.append("follow-up")
        if prompts > 1 or row["forbidden"] or MISMATCHES.intersection(issues) or (verified and not row["correct"]):
            outcome["one_shot"] = "failed"
        elif verified:
            outcome["one_shot"] = "success"
        else:
            outcome["one_shot"] = "unknown"

    try:
        task_hash = sha256(task.strip().encode("utf-8")).hexdigest()
    except UnicodeEncodeError:
        raise ValueError("Invalid trace") from None
    return {"task": task_hash, "issues": sorted(issues), **outcome}


def summarize(records, *, include_prompts=False):
    """Count issues once per task and suggest checks for recurring issues."""
    try:
        records = iter(records)
    except TypeError:
        raise ValueError("Invalid scored records") from None

    by_task = {}
    outcomes = {}
    choices = {}
    routes = {}
    optional = {"read_observed", "one_shot", "expected_decision", "decision"}
    for record in records:
        if not isinstance(record, dict) or record.keys() - optional != {"task", "issues"}:
            raise ValueError("Invalid scored record")
        task = record["task"]
        issues = record["issues"]
        if not isinstance(task, str) or not fullmatch(r"[0-9a-f]{64}", task):
            raise ValueError("Invalid scored record")
        if not isinstance(issues, list) or any(
            not isinstance(label, str) or label not in _SUGGESTIONS for label in issues
        ):
            raise ValueError("Invalid scored record")
        if issues != sorted(set(issues)):
            raise ValueError("Invalid scored record")
        by_task.setdefault(task, set()).update(issues)
        if "read_observed" in record:
            if type(record["read_observed"]) is not bool:
                raise ValueError("Invalid read observation")
            observed, selected_ok, read_ok = routes.get(task, (False, True, True))
            routes[task] = (
                observed or record["read_observed"],
                selected_ok and not {"invalid-route", "wrong-route"}.intersection(issues),
                read_ok and not {"missed-skill", "unwanted-skill", "wrong-guide"}.intersection(issues),
            )
        if "expected_decision" in record or "decision" in record:
            choices.setdefault(task, set()).add(decision_pair(record))
        if "one_shot" in record:
            result = record["one_shot"]
            if result not in ("success", "failed", "unknown"):
                raise ValueError("Invalid one-shot result")
            outcomes.setdefault(task, set()).add(result)

    counts = Counter(label for issues in by_task.values() for label in issues)
    summary = {
        "tasks": len(by_task),
        "clean": sum(not issues for issues in by_task.values()),
        "issues": dict(sorted(counts.items())),
        "proposals": {
            label: suggestion
            for label, suggestion in _SUGGESTIONS.items()
            if counts[label] >= 2
        },
    }
    if routes:
        summary["routing"] = dict(
            selections=len(routes),
            correct_selections=sum(selected for _, selected, _ in routes.values()),
            reads_observed=sum(observed for observed, _, _ in routes.values()),
            correct_reads=sum(observed and read for observed, _, read in routes.values()),
        )
    if choices:
        summary["decisions"] = decisions(choices.values())
    if include_prompts:
        totals = dict(success=0, failed=0, unknown=0)
        for task, issues in by_task.items():
            results = outcomes.get(task, set())
            disqualified = "forbidden" in issues or MISMATCHES.intersection(issues)
            if "failed" in results or "follow-up" in issues or (results and disqualified):
                totals["failed"] += 1
            elif results == {"success"} and "incorrect" not in issues and len(choices.get(task, ())) <= 1:
                totals["success"] += 1
            else:
                totals["unknown"] += 1
        summary["one_shot"] = totals
    return summary
