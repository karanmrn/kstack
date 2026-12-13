#!/usr/bin/env python3
"""Exercise vendored templates with tools installed in an external npm prefix."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(command, cwd):
    return subprocess.run(command, cwd=cwd, text=True, capture_output=True, check=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tools', required=True, type=Path, help='npm prefix with dependency-cruiser and typescript')
    parser.add_argument('--unsupported-tools', required=True, type=Path, help='npm prefix with dependency-cruiser and TypeScript 7.0.x')
    args = parser.parse_args()
    tools = args.tools.resolve()
    cruiser = tools / 'node_modules/.bin/depcruise'
    tsc = tools / 'node_modules/.bin/tsc'
    if not cruiser.is_file() or not tsc.is_file() or not shutil.which('shellcheck'):
        parser.error('Install dependency-cruiser, typescript and shellcheck before running this check')
    print('dependency-cruiser:', run([str(cruiser), '--version'], ROOT).stdout.strip(), flush=True)
    print('TypeScript:', run([str(tsc), '--version'], ROOT).stdout.strip(), flush=True)
    with tempfile.TemporaryDirectory(prefix='kstack-template-check-') as tmp:
        project = Path(tmp)
        os.symlink(tools / 'node_modules', project / 'node_modules', target_is_directory=True)
        shutil.copy(ROOT / 'skills/setup-ts-deep-modules/dependency-cruiser.config.cjs', project / '.dependency-cruiser.cjs')
        shutil.copy(ROOT / 'skills/setup-ts-deep-modules/check-boundaries.cjs', project / 'check-boundaries.cjs')
        (project / 'package.json').write_text(json.dumps({'scripts': {'lint:boundaries': 'node check-boundaries.cjs src/packages'}}))
        (project / 'tsconfig.json').write_text('{"compilerOptions":{"module":"NodeNext","moduleResolution":"NodeNext"}}\n')
        package = project / 'src/packages/example'
        (package / 'lib').mkdir(parents=True)
        (package / 'tests').mkdir()
        (package / 'lib/impl.ts').write_text('export const value = 42;\n')
        (package / 'index.ts').write_text('export { value } from "./lib/impl";\n')
        test = package / 'tests/example.test.ts'
        public = 'import { value } from "../index";\nconsole.log(value);\n'
        test.write_text(public)

        def check(label, expected, message=None):
            result = run(['npm', 'run', 'lint:boundaries'], project)
            print(f'{label}: exit={result.returncode}', flush=True)
            if result.returncode != expected:
                raise RuntimeError(f'{label}: expected exit {expected}.\n{result.stderr}\n{result.stdout}')
            if message and message not in result.stderr:
                raise RuntimeError(f'{label}: missing {message}:\n{result.stderr}\n{result.stdout}')

        check('clean', 0)
        test.write_text('import { value } from "../lib/impl";\nconsole.log(value);\n')
        check('private import', 1, 'tests-through-entrypoints')
        test.write_text(public)
        check('restored', 0)
        shutil.rmtree(package)
        empty = project / 'src/packages/empty'
        empty.mkdir()
        (empty / 'README.txt').write_text('No modules here.\n')
        (project / 'outside.ts').write_text('export const value = 1;\n')
        raw = run([str(cruiser), '--output-type', 'json', 'src/packages'], project)
        if raw.returncode != 0 or json.loads(raw.stdout)['summary']['totalCruised'] != 0:
            raise RuntimeError(f'Expected a successful zero-module report:\n{raw.stderr}\n{raw.stdout}')
        check('zero modules', 1, 'dependency-cruiser reported no modules')
        (empty / 'index.js').write_text('export const value = 1;\n')
        (empty / 'index.ts').write_text('export const value = 1;\n')
        (project / 'node_modules').unlink()
        os.symlink(args.unsupported_tools.resolve() / 'node_modules', project / 'node_modules', target_is_directory=True)
        check('unsupported TypeScript with JavaScript', 1, 'Unsupported TypeScript version: 7.0.')
        (project / 'node_modules').unlink()
        typescript = project / 'node_modules/typescript'
        typescript.mkdir(parents=True)
        (typescript / 'package.json').write_text(json.dumps({'name': 'typescript', 'version': '8.0.0'}))
        check('unsupported TypeScript 8', 1, 'Unsupported TypeScript version: 8.0.0')
        binary = project / 'node_modules/.bin'
        binary.mkdir()
        fake_cruiser = binary / 'depcruise'
        fake_cruiser.write_text('#!/bin/sh\nprintf \'%s\\n\' \'{"summary":{"totalCruised":1,"violations":[]}}\'\n')
        fake_cruiser.chmod(0o755)
        (typescript / 'package.json').write_text(json.dumps({'name': 'typescript', 'version': '7.1.0'}))
        check('supported TypeScript 7.1', 0)
    wizard = ROOT / 'skills/wizard/template.sh'
    for command in (['bash', '-n', str(wizard)], ['shellcheck', str(wizard)]):
        result = run(command, ROOT)
        if result.returncode:
            raise RuntimeError(f'{command[0]} failed:\n{result.stdout}{result.stderr}')
    print('wizard: bash syntax and ShellCheck clean')


if __name__ == '__main__':
    main()
