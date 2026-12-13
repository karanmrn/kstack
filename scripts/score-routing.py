#!/usr/bin/env python3
"""Score complete per-case skill selection results against labelled cases."""
import json
import sys
from pathlib import Path


def keyed(rows, boolean_key):
    result = {}
    if not isinstance(rows, list):
        raise ValueError('expected a JSON array')
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str):
            raise ValueError('each row needs a string id')
        if not row['id'] or row['id'] in result or type(row.get(boolean_key)) is not bool:
            raise ValueError('empty or duplicate id, or non-boolean result')
        result[row['id']] = row[boolean_key]
    if not result:
        raise ValueError('empty input')
    return result


def main():
    if len(sys.argv) != 3:
        print('Usage: score-routing.py CASES.json ANSWERS.json', file=sys.stderr)
        return 2
    try:
        cases = keyed(json.loads(Path(sys.argv[1]).read_text()), 'match')
        answers = keyed(json.loads(Path(sys.argv[2]).read_text()), 'selected')
        if cases.keys() != answers.keys():
            raise ValueError('answers must contain exactly the case ids')
    except (OSError, ValueError) as exc:
        print(f'invalid input: {exc}', file=sys.stderr)
        return 2
    false_positives = sum(not expected and answers[key] for key, expected in cases.items())
    false_negatives = sum(expected and not answers[key] for key, expected in cases.items())
    print(f'cases: {len(cases)}, false positives: {false_positives}, false negatives: {false_negatives}')
    return int(bool(false_positives or false_negatives))


if __name__ == '__main__':
    sys.exit(main())
