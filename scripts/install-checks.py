#!/usr/bin/env python3
"""Install one named user hook alongside existing hooks. Never replace core.hooksPath."""
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile

NAME = 'kstack-verification'
SOURCE = Path(__file__).with_name('kstack-check')
TARGET = Path.home()/'.local/bin/kstack-check'


def setting(key):
    proc = subprocess.run(['git', 'config', '--global', '--get-all', f'hook.{NAME}.{key}'],
                          text=True, capture_output=True)
    if proc.returncode not in (0, 1):
        raise SystemExit('Unable to read global hook settings.')
    return proc.stdout.splitlines()


def install():
    if not hasattr(tarfile, 'data_filter'):
        raise SystemExit('Use a patched Python with tarfile.data_filter.')
    if os.environ.get('GIT_CONFIG_GLOBAL') == os.devnull:
        raise SystemExit('Git global configuration is disabled.')
    command = shlex.join([str(TARGET), 'pre-push'])
    probe = subprocess.run(['git', '-c', f'hook.{NAME}.command=true',
                            '-c', f'hook.{NAME}.event=pre-push', 'hook', 'list', 'pre-push'],
                           text=True, capture_output=True)
    if probe.returncode or NAME not in probe.stdout.splitlines():
        raise SystemExit('Use Git with named hook support from inside a repository.')
    settings = {'command':command, 'event':'pre-push'}
    for key, value in settings.items():
        if setting(key) not in ([], [value]):
            raise SystemExit('An existing named hook conflicts with this installation.')
    python = shutil.which('python3')
    if not python or not os.path.samefile(python, sys.executable):
        python = sys.executable
    if any(char.isspace() for char in python):
        raise SystemExit('Choose a Python interpreter path without spaces.')
    data = b'#!'+os.fsencode(python)+b'\n'+SOURCE.read_bytes().split(b'\n', 1)[1]
    driver = Path.home()/'.local/share/kstack-check/codex-driver.py'
    guide = driver.with_name('verification.md')
    files = [(TARGET, data, 0o700), (driver, SOURCE.with_name(driver.name).read_bytes(), 0o600),
             (guide, (SOURCE.parents[1]/'docs'/guide.name).read_bytes(), 0o600)]
    for name in ('factory.py', 'factory_scores.py', 'factory_behavior.py', 'factory_stats.py', 'factory.yaml'):
        files.append((driver.with_name(name), SOURCE.with_name(name).read_bytes(), 0o600))
    for path, content, mode in files:
        if path.is_symlink() or (path.exists() and path.read_bytes() != content):
            raise SystemExit(f'Preserve your existing {path} outside the install directory before updating.')
    for path, content, mode in files:
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if not path.exists():
            with tempfile.NamedTemporaryFile(dir=path.parent) as f:
                f.write(content)
                f.flush()
                os.chmod(f.name, mode)
                os.link(f.name, path)
    subprocess.run([TARGET, '--help'], stdout=subprocess.DEVNULL, check=True)
    for key, value in settings.items():
        if not setting(key):
            subprocess.run(['git','config','--global',f'hook.{NAME}.{key}',value],check=True)
    active = subprocess.check_output(['git','hook','list','pre-push'],text=True).splitlines()
    if NAME not in active:
        raise SystemExit('The hook is configured but disabled. Inspect git hook list pre-push.')
    print('Installed', TARGET, 'and', NAME)


if __name__ == '__main__':
    install()
