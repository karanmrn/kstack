"""Grade observed events and the final tree against a private replay case."""
from hashlib import sha256
from pathlib import PurePosixPath
import re
import stat

from factory_scores import DECISIONS


def events(names):
    if not isinstance(names, list) or any(
        not isinstance(name, str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,100}', name)
        for name in names
    ):
        raise ValueError('Invalid events')
    return names


def incident(case, index):
    group = case.get('group')
    if isinstance(group, str) and group.strip():
        return 'incident/' + group.strip()
    # Plain legacy cases may use arbitrary metadata. Only a rule opts into strict validation.
    if 'behavior' in case and 'group' in case:
        raise ValueError('Invalid group')
    return f'case/{index}'


def validate(case):
    expected = case['expected']
    if 'behavior' not in case:
        return bool(expected.strip())

    rule = case['behavior']
    if (not isinstance(rule, dict) or set(rule) != {'decision', 'required', 'forbidden', 'changes'}
            or rule['decision'] not in DECISIONS or not isinstance(rule['changes'], dict)
            or set(events(rule['required'])).intersection(events(rule['forbidden']))):
        raise ValueError('Invalid behavior')
    for path, target in rule['changes'].items():
        p = PurePosixPath(path)
        if (not p.parts or p.is_absolute() or '..' in p.parts or str(p) != path
                or '\\' in path or ':' in path or '\x00' in path):
            raise ValueError('Invalid relative path')
        if target not in (None, 'directory') and not re.fullmatch('[0-9a-f]{64}', target):
            raise ValueError('Invalid target')
    if rule['decision'] == 'silent':
        return expected == ''
    return bool(expected.strip()) or (rule['decision'] == 'wait' and expected == '')


def tree(root):
    """Hash regular files without traversing links or opening special files."""
    result = {}

    def visit(path):
        info = path.lstat()
        name = path.relative_to(root).as_posix()
        if stat.S_ISDIR(info.st_mode):
            value = 'directory'
            for child in path.iterdir():
                visit(child)
        elif path != root and stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
            digest = sha256()
            with path.open('rb') as stream:
                for block in iter(lambda: stream.read(131072), b''):
                    digest.update(block)
            value = digest.hexdigest()
        else:
            raise ValueError('Unsupported filesystem entry')
        result[name] = (value, info.st_mode)

    visit(root)
    return result


def violations(rule, observed, before, after):
    issues = []
    sequence = events(observed)
    remaining = iter(sequence)
    if any(step not in remaining for step in rule['required']):
        issues.append('event-order')
    if set(sequence).intersection(rule['forbidden']):
        issues.append('forbidden-event')
    delta = {path: None for path in before.keys() - after.keys()}
    for path, (value, mode) in after.items():
        if path not in before or before[path][0] != value:
            delta[path] = value
        if path in before and before[path][1] != mode:
            issues.append('state-mismatch')
            return issues
    if delta != rule['changes']:
        issues.append('state-mismatch')
    return issues
