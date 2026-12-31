from fractions import Fraction
from math import comb


def paired(rows, groups):
    def invalid():
        raise ValueError('Invalid data')

    if not isinstance(groups, list) or not groups:
        invalid()
    if any(not isinstance(key, str) or not key.strip() for key in groups):
        invalid()
    if not isinstance(rows, list):
        invalid()
    keys = [key.strip() for key in groups]
    results = {}
    for row in rows:
        if not isinstance(row, dict):
            invalid()
        case = row.get('case')
        trial = row.get('trial')
        arm = row.get('arm')
        issues = row.get('issues')
        if (type(case) is not int or not 0 <= case < len(keys)
                or type(trial) is not int or trial not in (0, 1)
                or not isinstance(arm, str) or arm not in ('baseline', 'candidate')
                or not isinstance(issues, list)
                or any(not isinstance(issue, str) or not issue.strip() for issue in issues)):
            invalid()
        slot = (case, trial, arm)
        if slot in results:
            invalid()
        results[slot] = not issues
    if len(results) != 4 * len(keys):
        invalid()
    totals = {}
    counts = {}
    for case, key in enumerate(keys):
        delta = sum(int(results[case, trial, 'candidate']) - int(results[case, trial, 'baseline'])
                    for trial in (0, 1))
        totals[key] = totals.get(key, 0) + delta
        counts[key] = counts.get(key, 0) + 1
    differences = [Fraction(total, 2 * counts[key]) for key, total in totals.items()]
    wins = sum(value > 0 for value in differences)
    losses = sum(value < 0 for value in differences)
    ties = len(differences) - wins - losses
    n = wins + losses
    sign_p = min(Fraction(1), Fraction(2 * sum(comb(n, k) for k in range(min(wins, losses) + 1)), 2 ** n))
    return dict(cases=len(keys), groups=len(differences), wins=wins, losses=losses,
                ties=ties, mean_delta=float(sum(differences) / len(differences)), sign_p=float(sign_p))
