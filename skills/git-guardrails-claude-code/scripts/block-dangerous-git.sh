#!/bin/bash
# Read the hook input before handing it to the parser.
INPUT=$(cat)
HOOK_INPUT="$INPUT" python3 - <<'PY'
import json
import os
import shlex
import sys

try:
    command = json.loads(os.environ['HOOK_INPUT'])['tool_input']['command']
    lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|()<>')
    lexer.whitespace_split = True
    tokens = list(lexer)
except (KeyError, TypeError, ValueError):
    print('BLOCKED: unable to parse command', file=sys.stderr)
    sys.exit(2)

for index, token in enumerate(tokens):
    if os.path.basename(token) != 'git':
        continue
    i = index + 1
    while i < len(tokens):
        option = tokens[i]
        if option in ('-C', '-c', '--git-dir', '--work-tree', '--namespace', '--config-env', '--exec-path'):
            i += 2
        elif option.startswith('-'):
            i += 1
        else:
            break
    if i >= len(tokens):
        continue
    subcommand = tokens[i]
    args = []
    for arg in tokens[i + 1:]:
        if arg and all(c in ';&|()<>' for c in arg):
            break
        args.append(arg)
    dangerous = (
        subcommand in ('push', 'clean')
        or (subcommand == 'reset' and '--hard' in args)
        or (subcommand == 'branch' and any(a.startswith('-') and not a.startswith('--') and 'D' in a for a in args))
        or (subcommand == 'checkout' and '.' in args)
        or (subcommand == 'restore' and ('.' in args or any(a == '-s' or a.startswith('-s') or a == '--source' or a.startswith('--source=') for a in args)))
    )
    if dangerous:
        print('BLOCKED: dangerous git command requires explicit authority.', file=sys.stderr)
        sys.exit(2)
PY
