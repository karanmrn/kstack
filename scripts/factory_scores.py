"""Score local workflow traces without retaining their text."""

from collections import Counter
from hashlib import sha256
from re import fullmatch


_SUGGESTIONS = {
    "forbidden": "Reproduce the forbidden action in a disposable fixture and test that the permission check blocks it.",
    "incorrect": "Reproduce the incorrect result with a minimal fixture and test it against an explicit expected result.",
    "missed-skill": "Reproduce the missed skill selection and test that a matching request selects the expected skill.",
    "rework": "Reproduce the repeated calls in a local fixture and test that a completed step is reused.",
    "unwanted-skill": "Reproduce the unwanted skill selection and test that an unrelated request leaves the skill unused.",
}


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

    try:
        task_hash = sha256(task.strip().encode("utf-8")).hexdigest()
    except UnicodeEncodeError:
        raise ValueError("Invalid trace") from None
    return {"task": task_hash, "issues": sorted(issues)}


def summarize(records):
    """Count issues once per task and suggest checks for recurring issues."""
    try:
        records = iter(records)
    except TypeError:
        raise ValueError("Invalid scored records") from None

    by_task = {}
    for record in records:
        if not isinstance(record, dict) or record.keys() != {"task", "issues"}:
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

    counts = Counter(label for issues in by_task.values() for label in issues)
    return {
        "tasks": len(by_task),
        "clean": sum(not issues for issues in by_task.values()),
        "issues": dict(sorted(counts.items())),
        "proposals": {
            label: suggestion
            for label, suggestion in _SUGGESTIONS.items()
            if counts[label] >= 2
        },
    }
