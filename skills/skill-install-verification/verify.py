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

    def visit(path, ancestors):
        relative = path.relative_to(root).as_posix()
        metadata = path.lstat()
        mode = stat.S_IMODE(metadata.st_mode)
        if stat.S_ISLNK(metadata.st_mode):
            target = path.stat()
            result[relative] = {'type': 'symlink', 'target': os.readlink(path), 'mode': mode,
                                'target_mode': stat.S_IMODE(target.st_mode)}
            metadata = target
        elif stat.S_ISDIR(metadata.st_mode):
            result[relative] = {'type': 'directory', 'mode': mode}
        if stat.S_ISREG(metadata.st_mode):
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if relative in result:
                result[relative]['sha256'] = digest
            else:
                result[relative] = {'type': 'file', 'sha256': digest, 'mode': mode}
        elif stat.S_ISDIR(metadata.st_mode):
            identity = (metadata.st_dev, metadata.st_ino)
            if identity in ancestors:
                raise ValueError(f'symlink cycle at {relative}')
            for child in sorted(path.iterdir()):
                visit(child, ancestors | {identity})
        else:
            raise ValueError(f'unsupported path: {relative}')

    metadata = root.stat()
    for path in sorted(root.iterdir()):
        visit(path, {(metadata.st_dev, metadata.st_ino)})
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
    try:
        files = inventory(args.root)
    except (OSError, ValueError) as exc:
        print(f'Cannot verify installed paths: {exc}')
        return 1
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
