#!/bin/bash
read -r -d '' script <<'PY'
import json
import os
import shlex
import sys

try:
    command = json.load(sys.stdin)['tool_input']['command']
except (KeyError, TypeError, ValueError):
    print('BLOCKED: unable to parse command', file=sys.stderr)
    sys.exit(2)


def tokenize(command):
    lexer = shlex.shlex(command, posix=True, punctuation_chars=';&|()<>')
    lexer.whitespace_split = True
    return list(lexer)


def substitutions(command):
    nested = []
    result = []
    quote = None
    i = 0
    while i < len(command):
        char = command[i]
        if char == '\\' and quote != "'" and i + 1 < len(command):
            result.append(command[i:i + 2])
            i += 2
            continue
        if char == "'" and quote != '"':
            quote = None if quote == "'" else "'"
        elif char == '"' and quote != "'":
            quote = None if quote == '"' else '"'
        if quote != "'" and command.startswith('$(', i):
            start = i + 2
            depth = 1
            i = start
            inner_quote = None
            while i < len(command) and depth:
                char = command[i]
                if char == '\\' and inner_quote != "'":
                    i += 2
                    continue
                if char == "'" and inner_quote != '"':
                    inner_quote = None if inner_quote == "'" else "'"
                elif char == '"' and inner_quote != "'":
                    inner_quote = None if inner_quote == '"' else '"'
                elif inner_quote is None:
                    if char == '(':
                        depth += 1
                    elif char == ')':
                        depth -= 1
                i += 1
            if depth:
                raise ValueError('unclosed substitution')
            nested.append(command[start:i - 1])
            result.append('substitution')
            continue
        result.append(char)
        i += 1
    return ''.join(result), nested


def clean_is_dry_run(args):
    i = 0
    while i < len(args):
        arg = args[i]
        if arg == '--':
            break
        if arg in ('-e', '--exclude'):
            i += 2
            continue
        if arg == '--dry-run':
            return True
        if arg.startswith('-') and not arg.startswith('--'):
            for option in arg[1:]:
                if option == 'e':
                    if arg.endswith('e'):
                        i += 1
                    break
                if option == 'n':
                    return True
        i += 1
    return False


pending = [command]
while pending:
    try:
        source, nested = substitutions(pending.pop())
        pending.extend(nested)
        tokens = tokenize(source)
    except (TypeError, ValueError):
        print('BLOCKED: unable to parse command', file=sys.stderr)
        sys.exit(2)
    for index, token in enumerate(tokens):
        if os.path.basename(token) in ('sh', 'bash', 'dash', 'zsh', 'ksh'):
            for i in range(index + 1, len(tokens)):
                if tokens[i] == '-c' and i + 1 < len(tokens):
                    pending.append(tokens[i + 1])
                    break
                if not tokens[i].startswith('-'):
                    break
        if os.path.basename(token) != 'git':
            continue
        args = []
        for arg in tokens[index + 1:]:
            if arg and all(c in ';&|()<>' for c in arg):
                break
            args.append(arg)
        dangerous = (
            'push' in args
            or ('clean' in args and not clean_is_dry_run(args[args.index('clean') + 1:]))
            or ('reset' in args and '--hard' in args)
            or ('branch' in args and any(a.startswith('-') and not a.startswith('--') and 'D' in a for a in args))
            or ('checkout' in args and '.' in args)
            or ('restore' in args and ('.' in args or any(a == '-s' or a.startswith('-s') or a == '--source' or a.startswith('--source=') for a in args)))
        )
        if dangerous:
            print('BLOCKED: dangerous git command requires explicit authority.', file=sys.stderr)
            sys.exit(2)
print('ALLOW')
PY
if result=$(python3 -I -c "$script") && [ "$result" = ALLOW ]; then
    exit 0
fi
exit 2
