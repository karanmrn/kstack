#!/usr/bin/env python3
"""Install core skills with required companions, a profile, or an optional family."""
import argparse
import shutil
import subprocess
import sys
import tempfile
from collections import deque
from pathlib import Path

# A preview must also leave a fresh checkout free of Python cache files.
if __name__ == '__main__':
    sys.dont_write_bytecode = True

import kstack


def core_selection(root, manifest, roots):
    """Resolve all required calls before writing. Shared companions appear once."""
    core = {s['name']: s for s in manifest['skills']}
    dependencies = manifest.get('dependencies', {})
    selected = {}
    pending = deque(roots)
    while pending:
        name = pending.popleft()
        if name in selected:
            continue
        if name not in core:
            raise SystemExit('Unknown core skill: ' + name)
        skill = core[name]
        if skill['source'] != manifest['repository'] and skill.get('license') not in kstack.REDISTRIBUTABLE:
            raise SystemExit('Link-only skill: ' + name)
        if not (root / 'skills' / name / 'SKILL.md').is_file():
            raise SystemExit('Missing core skill: ' + name)
        selected[name] = skill
        pending.extend(dependencies.get(name, {}).get('required', []))
    return list(selected.values())


def optional_selection(manifest, family):
    optional = manifest.get('optional', [])
    if family != 'all' and not any(family in kstack.optional_families(s) for s in optional):
        raise SystemExit('Unknown optional family: ' + family)
    return [s for s in optional if s['license'] in kstack.REDISTRIBUTABLE
            and (family == 'all' or family in kstack.optional_families(s))]


def exists(path):
    return path.is_symlink() or path.exists()


def check_target(target, selected):
    for directory in (target.parent, target):
        if exists(directory) and not directory.is_dir():
            raise SystemExit(f'Conflict: {directory} must be a directory. Check the path or link before retrying.')
    for skill in selected:
        name = skill['name']
        if not name or name in ('.', '..') or Path(name).name != name:
            raise SystemExit(f'Invalid destination name: {name!r}')


def preserve(destination, optional):
    if not exists(destination):
        return False
    if not optional and not (destination / 'SKILL.md').is_file():
        raise SystemExit(f'Conflict: {destination} has no SKILL.md. Move it aside and retry.')
    return True


def preview(root, manifest, selected, target, optional):
    print(f'Target: {target} (resolved: {target.resolve()})')
    print('Host policies assume clean settings and host discovery. Preserved copies may differ.')
    print('Claude after sync assumes verified ownership and no existing override.')
    revision = 'local export (unknown commit)'
    if not optional and (root / '.git').exists() and shutil.which('git'):
        result = subprocess.run(['git', '-C', str(root), 'rev-parse', '--verify', 'HEAD'],
                                capture_output=True, text=True)
        if result.returncode == 0:
            revision = result.stdout.strip()
    if not optional:
        print(f'Core files: {root} at {revision}, including any local edits.')
    for skill in selected:
        name = skill['name']
        destination = target / name
        action = 'preserve' if exists(destination) else 'install'
        print(f"{action} {name}  {skill['source']}@{skill.get('commit', revision)}")
        if action == 'preserve':
            detail = 'existing copy, contents unverified'
            if not (destination / 'SKILL.md').is_file():
                detail = 'missing SKILL.md' if optional else 'missing SKILL.md, blocks this install'
            print(f'  conflict: {destination} ({detail})')
        if optional:
            print('  Host policies and companions unknown until upstream inspection.')
            continue
        claude, codex, after = kstack.invocation_modes(root, skill, manifest)
        print(f'  Claude={claude}, Codex={codex}, Claude after sync={after}')
        links = manifest.get('dependencies', {}).get(name, {})
        if links.get('required'):
            print('  required: ' + ', '.join(links['required']))
        for sibling, condition in links.get('conditional', {}).items():
            print(f'  conditional: {sibling} ({condition})')
        if links.get('reference_only'):
            print('  reference-only: ' + ', '.join(links['reference_only']))
    print('Recovery: To replace a copy, move its folder or link outside the skills directory first.')
    print('To roll back, move new copies aside and restore the originals. Restart your agent.')


def optional_source(skill, temp, repos):
    key = (skill['source'], skill['commit'])
    if key not in repos:
        path = Path(temp) / str(len(repos))
        source = skill['source']
        if not source.startswith('/'):
            source = 'https://github.com/' + source + '.git'
        subprocess.run(['git', 'clone', '-q', '--no-checkout', source, str(path)], check=True)
        subprocess.run(['git', '-C', str(path), 'checkout', '-q', '--detach', skill['commit']], check=True)
        repos[key] = path
    source = repos[key] / skill['path']
    if not (source / 'SKILL.md').is_file():
        raise SystemExit('Missing upstream skill: ' + skill['name'])
    license_id, license_text = kstack.skill_license(repos[key], source)
    if license_id not in kstack.REDISTRIBUTABLE:
        raise SystemExit('Missing redistributable upstream licence: ' + skill['name'])
    note = kstack.upstream_note(skill, skill['commit'], license_id, license_text, [])
    return source, note


def install(root, selected, target, optional):
    # Check the complete selection before copying, then recheck at publication.
    pending = []
    for skill in selected:
        destination = target / skill['name']
        if preserve(destination, optional):
            print(f'Preserved {destination}. Check this existing copy before use.')
        else:
            pending.append(skill)
    target.mkdir(parents=True, exist_ok=True)
    installed = 0
    with tempfile.TemporaryDirectory(prefix='kstack-install-') as temp:
        repos = {}
        for skill in pending:
            destination = target / skill['name']
            source, note = root / 'skills' / skill['name'], None
            if optional:
                source, note = optional_source(skill, temp, repos)
            with tempfile.TemporaryDirectory(prefix='.kstack-', dir=target) as staging:
                staged = Path(staging) / skill['name']
                shutil.copytree(source, staged, ignore=None if optional else kstack.ignore_entries)
                if note is not None:
                    (staged / kstack.UPSTREAM_NOTE).write_text(note, encoding='utf-8')
                if preserve(destination, optional):
                    continue
                staged.rename(destination)
            installed += 1
    print(f'Installed {installed} skills to {target}. Preserved {len(selected) - installed} existing folders.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=kstack.REPO_ROOT, help=argparse.SUPPRESS)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--skill', action='append', help='core skill name (repeat for more skills)')
    group.add_argument('--profile', help='named core profile from kstack.json')
    group.add_argument('--optional', nargs='?', const='all', help='all optional skills or one family')
    parser.add_argument('--preview', '--dry-run', action='store_true', help='show the local plan without writing or downloading')
    args = parser.parse_args()
    root = args.root.resolve()
    manifest = kstack.load_manifest(root)
    kstack.validate_optional_destinations(manifest)
    optional = args.optional is not None
    if optional:
        selected = optional_selection(manifest, args.optional)
    else:
        roots = args.skill
        if args.profile is not None:
            profiles = manifest.get('profiles', {})
            if args.profile not in profiles:
                parser.error('choose a profile: ' + ', '.join(profiles))
            roots = profiles[args.profile]
        selected = core_selection(root, manifest, roots)
    target = Path.home() / '.agents' / 'skills'
    check_target(target, selected)
    if args.preview:
        preview(root, manifest, selected, target, optional)
    else:
        install(root, selected, target, optional)


if __name__ == '__main__':
    main()
