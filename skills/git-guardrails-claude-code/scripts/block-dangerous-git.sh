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
except (KeyError, TypeError, ValueError):
    print('BLOCKED: unable to parse command', file=sys.stderr)
    sys.exit(2)

def tokenize(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|()<>')
    lexer.whitespace_split = True
    return list(lexer)

try:
    pending = [tokenize(command)]
except (TypeError, ValueError):
    print('BLOCKED: unable to parse command', file=sys.stderr)
    sys.exit(2)

seen = {command}
while pending:
  tokens = pending.pop()
  for index, token in enumerate(tokens):
    if 'git' in token and token not in seen:
        seen.add(token)
        try:
            nested = tokenize(token)
            if nested != [token]:
                pending.append(nested)
        except ValueError:
            pass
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
    clean_options = args[:args.index('--')] if '--' in args else args
    clean_dry_run = any(a in ('--dry-run',) or (a.startswith('-') and not a.startswith('--') and 'n' in a[1:]) for a in clean_options)
    clean_force = any(a == '--force' or (a.startswith('-') and not a.startswith('--') and 'f' in a[1:]) for a in clean_options)
    dangerous = (
        subcommand == 'push'
        or (subcommand == 'clean' and clean_force and not clean_dry_run)
        or (subcommand == 'reset' and '--hard' in args)
        or (subcommand == 'branch' and any(a.startswith('-') and not a.startswith('--') and 'D' in a for a in args))
        or (subcommand == 'checkout' and '.' in args)
        or (subcommand == 'restore' and ('.' in args or any(a == '-s' or a.startswith('-s') or a == '--source' or a.startswith('--source=') for a in args)))
    )
    if dangerous:
        print('BLOCKED: dangerous git command requires explicit authority.', file=sys.stderr)
        sys.exit(2)
PY
