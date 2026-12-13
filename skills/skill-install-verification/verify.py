#!/usr/bin/env python3
"""Record installed files and check that a recorded copy remains unchanged."""
import argparse
import hashlib
import json
import os
import stat
from pathlib import Path


def inventory(root):
    result = {}
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root).as_posix()
        mode = stat.S_IMODE(path.lstat().st_mode)
        if path.is_symlink():
            result[relative] = {'type': 'symlink', 'target': os.readlink(path), 'mode': mode}
        elif path.is_file():
            result[relative] = {'type': 'file', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'mode': mode}
        elif path.is_dir():
            result[relative] = {'type': 'directory', 'mode': mode}
    return result


def missing(root, required):
    return [name for name in required if not (root / name / 'SKILL.md').is_file()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['snapshot', 'check'])
    parser.add_argument('root', type=Path, help='installed skills directory')
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--require', action='append', default=[], help='required sibling folder name')
    args = parser.parse_args()
    if not args.root.is_dir():
        parser.error('skills directory does not exist')
    if any(Path(name).name != name or name in ('.', '..') for name in args.require):
        parser.error('required skill must be a folder name')
    files = inventory(args.root)
    if args.action == 'snapshot':
        absent = missing(args.root, args.require)
        if absent:
            print('Missing required skills: ' + ', '.join(absent))
            return 1
        args.snapshot.write_text(json.dumps({'files': files, 'required': args.require}, indent=2) + '\n')
        print(f'Recorded {len(files)} paths')
        return 0
    baseline = json.loads(args.snapshot.read_text())
    absent = missing(args.root, baseline['required'] + args.require)
    changed = [name for name, expected in baseline['files'].items() if files.get(name) != expected]
    for name in absent:
        print('Missing required skill: ' + name)
    for name in changed:
        print('Changed or missing path: ' + name)
    if not absent and not changed:
        print('Recorded paths and required skills are unchanged')
        return 0
    return 1


if __name__ == '__main__':
    raise SystemExit(main())
