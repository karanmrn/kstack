#!/usr/bin/env python3
"""Rehearse an ordered integration in a disposable clone."""

import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(args, cwd, *, check=True, env=None):
    print('+', ' '.join(map(str, args)), flush=True)
    return subprocess.run(args, cwd=cwd, check=check, text=True, env=env)


def output(args, cwd):
    return subprocess.check_output(args, cwd=cwd, text=True).strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('refs', nargs='+', help='local Git refs or GitHub PR numbers, in merge order')
    args = parser.parse_args()
    source = Path(output(['git', 'rev-parse', '--show-toplevel'], Path.cwd()))
    base = output(['git', 'rev-parse', '--verify', 'master^{commit}'], source)
    print(f'Base master: {base}', flush=True)
    for command in (['git', '--version'], ['python3', '--version'], ['node', '--version'], ['bun', '--version']):
        try:
            run(command, source, check=False)
        except FileNotFoundError:
            print(f'{command[0]}: unavailable', flush=True)
    print('GitHub CI: not configured. Test skips appear in the runner output.', flush=True)
    with tempfile.TemporaryDirectory(prefix='kstack-integration-') as temp:
        checkout = Path(temp) / 'checkout'
        run(['git', 'clone', '--no-local', '--quiet', '--no-checkout', str(source), str(checkout)], source)
        run(['git', 'checkout', '--detach', base], checkout)
        env = os.environ.copy()
        env.update({'GIT_AUTHOR_NAME': 'kstack integration', 'GIT_AUTHOR_EMAIL': 'integration@example.invalid',
                    'GIT_COMMITTER_NAME': 'kstack integration', 'GIT_COMMITTER_EMAIL': 'integration@example.invalid',
                    'GIT_AUTHOR_DATE': '2000-01-01T00:00:00Z', 'GIT_COMMITTER_DATE': '2000-01-01T00:00:00Z'})
        for ref in args.refs:
            if ref.isdecimal():
                remote = output(['git', 'remote', 'get-url', 'origin'], source)
                fetch_ref = f'refs/pull/{ref}/head'
            else:
                remote = str(source)
                fetch_ref = output(['git', 'rev-parse', '--verify', f'{ref}^{{commit}}'], source)
            run(['git', 'fetch', '--no-tags', remote, fetch_ref], checkout)
            sha = output(['git', 'rev-parse', 'FETCH_HEAD'], checkout)
            print(f'Input {ref}: {sha}', flush=True)
            merged = run(['git', 'merge', '--no-ff', '--no-edit', sha], checkout, check=False, env=env)
            if merged.returncode:
                print(f'Merge failed for {ref}. Conflicts:', flush=True)
                run(['git', 'diff', '--name-only', '--diff-filter=U'], checkout, check=False)
                return 1
        combined = output(['git', 'rev-parse', 'HEAD'], checkout)
        print(f'Combined commit: {combined}', flush=True)
        tests = run(['sh', 'scripts/test-all.sh'], checkout, check=False)
        render_checkout = Path(temp) / 'render-checkout'
        run(['git', 'clone', '--no-local', '--quiet', '--no-checkout', str(checkout), str(render_checkout)], checkout)
        run(['git', 'checkout', '--detach', combined], render_checkout)
        rendered = run(['python3', 'scripts/kstack.py', 'render'], render_checkout, check=False)
        changes = output(['git', 'status', '--porcelain', '--untracked-files=all'], render_checkout)
        if changes:
            print('Generated files are stale or rendering changed the checkout:\n' + changes, flush=True)
        else:
            print('Generated files are current.', flush=True)
        print(f'Results: render={rendered.returncode} freshness={"failed" if changes else "passed"} tests={tests.returncode}', flush=True)
        return int(bool(rendered.returncode or changes or tests.returncode))


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (subprocess.CalledProcessError, FileNotFoundError) as error:
        print(f'Integration check failed: {error}', file=sys.stderr)
        sys.exit(1)
