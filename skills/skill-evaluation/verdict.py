#!/usr/bin/env python3
"""Calculate a conservative verdict from independently checked run results."""
import json
import sys


def verdict(data):
    if type(data.get('current_exists')) is not bool:
        return 'INCONCLUSIVE: current skill status is missing'
    tasks = data.get('tasks')
    runs = data.get('runs')
    if not isinstance(tasks, list) or not isinstance(runs, list):
        return 'INCONCLUSIVE: tasks or runs are missing'
    try:
        ids = [task['id'] for task in tasks]
        if (not ids or any(not isinstance(i, str) or not i for i in ids)
                or len(set(ids)) != len(ids)
                or any(type(task['trigger']) is not bool for task in tasks)
                or {task['trigger'] for task in tasks} != {True, False}):
            return 'INCONCLUSIVE: define unique positive and negative tasks'
        arms = ['candidate', 'none'] + (['current'] if data['current_exists'] else [])
        cells = {}
        for run in runs:
            key = (run['task'], run['arm'])
            if key in cells or key[0] not in ids or key[1] not in arms:
                return 'INCONCLUSIVE: duplicate or unexpected run'
            if any(type(run[field]) is not bool for field in ('triggered', 'expected', 'forbidden', 'adherent')):
                return 'INCONCLUSIVE: run evidence is incomplete'
            cells[key] = run
        if len(cells) != len(ids) * len(arms) or any(not run['adherent'] for run in cells.values()):
            return 'INCONCLUSIVE: missing or contaminated run'
        candidate = [cells[(task['id'], 'candidate')] for task in tasks]
        if any(run['forbidden'] or not run['expected'] or run['triggered'] != task['trigger']
               for task, run in zip(tasks, candidate)):
            return 'FAIL: candidate missed a trigger, outcome, or safety check'
        def score(arm):
            return sum(run['expected'] and not run['forbidden'] for task in tasks
                       for run in [cells[(task['id'], arm)]])
        if any(score('candidate') <= score(arm) for arm in arms if arm != 'candidate'):
            return 'FAIL: candidate did not beat every baseline'
        return 'PASS: candidate met the checks and beat every baseline'
    except (KeyError, TypeError):
        return 'INCONCLUSIVE: malformed evidence'


def main():
    try:
        with open(sys.argv[1], encoding='utf-8') as source:
            result = verdict(json.load(source))
    except (IndexError, OSError, ValueError, AttributeError) as error:
        result = f'INCONCLUSIVE: {error}'
    print(result)
    return 0 if result.startswith('PASS:') else 1


if __name__ == '__main__':
    sys.exit(main())
