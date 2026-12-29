"""Explicit skill reads on an isolated Codex app-server. Run via kstack-check."""
import hashlib
import json
import os
from pathlib import Path
import platform
import pwd
import secrets
import signal
import subprocess
import sys
import tempfile


SHUTDOWN_SECONDS = 5


def check(condition, message):
    if not condition:
        raise ValueError(message)


def identifier(value):
    check(isinstance(value, str) and value.strip(), 'Missing event identity.')
    return value


def digest(data):
    return hashlib.sha256(data).hexdigest()


class Server:
    def __init__(self, process):
        self.process = process
        self.sequence = 0
        self.early = []

    def send(self, **packet):
        self.process.stdin.write(json.dumps(packet) + '\n')
        self.process.stdin.flush()

    def receive(self, *, draining=False):
        line = self.process.stdout.readline()
        if draining and not line:
            return None
        msg = json.loads(line)
        check('error' not in msg and msg.get('method') != 'model/rerouted',
              'Codex reported an error or changed the model.')
        return msg

    def call(self, method, **params):
        self.sequence += 1
        self.send(id=self.sequence, method=method, params=params)
        while True:
            msg = self.receive()
            if 'id' in msg:
                check(type(msg['id']) is int and msg['id'] == self.sequence and 'result' in msg,
                      'Unexpected server request.')
                return msg['result']
            # The server may publish thread/started and turn/started before
            # returning their IDs. Verify these with the normal event stream.
            check(msg['method'] in ('remoteControl/status/changed', 'account/updated',
                  'account/rateLimits/updated', 'thread/started', 'thread/settings/updated',
                  'thread/status/changed') or
                  (method == 'turn/start' and msg['method'] in ('turn/started', 'error')), 'Unexpected early activity.')
            self.early.append(msg)


def discover(server, work):
    catalog, = server.call('skills/list', cwds=[str(work)], forceReload=True)['data']
    check(Path(catalog['cwd']) == work and not catalog['errors'], 'Cannot verify skill discovery.')
    entries = [s for s in catalog['skills'] if s['scope'] == 'repo']
    root = work/'.agents/skills'
    if not root.exists() and not entries:
        return None, None
    check(len(entries) == 1, 'Expected exactly one project skill.')
    skill = entries[0]
    path = Path(skill['path'])
    check(skill['enabled'] and path == root/path.parent.name/'SKILL.md' and path.resolve() == path
          and skill['name'] == path.parent.name, 'Wrong skill source or identity.')
    return path, digest(path.read_bytes())


READ = dict(type='function', name='read_skill', description='Read the named skill instructions.',
            inputSchema=dict(type='object', properties={}, required=[], additionalProperties=False))


def observe(server, thread, turn, path, trace):
    pending = {}
    requests = set()
    answer = None
    message = None
    messages = set()
    chunks = []
    complete = False
    output_started = False
    trace['rateLimits'] = 0
    early = iter(server.early)
    while True:
        msg = next(early, None) or server.receive(draining=complete)
        if msg is None:
            return answer
        if complete:
            check('id' not in msg and msg['method'] in ('thread/status/changed', 'thread/tokenUsage/updated',
                  'account/updated', 'account/rateLimits/updated', 'remoteControl/status/changed'),
                  'Unexpected activity after turn completion.')
        method, params = msg['method'], msg['params']
        if method == 'error' and 'id' not in msg:
            # Only the server can continue an untouched, rate-limited turn.
            check(not output_started and params.get('threadId') == thread and params.get('turnId') == turn
                  and params.get('willRetry') is True and params.get('error', {}).get('codexErrorInfo')
                  == {'responseStreamDisconnected': {'httpStatusCode': 429}}, 'Codex turn failed.')
            trace['rateLimits'] += 1
            continue
        if method.startswith('item/') and params.get('item', {}).get('type') != 'userMessage':
            output_started = True
        if 'id' in msg:
            check(method == 'item/tool/call' and params['threadId'] == thread and params['turnId'] == turn
                  and params.get('namespace') is None and params['tool'] == READ['name']
                  and params['arguments'] == {} and path is not None,
                  'Unexpected tool request.')
            rpc = msg['id']
            if type(rpc) is not int:
                identifier(rpc)
            check(rpc not in requests, 'Repeated request ID.')
            requests.add(rpc)
            call = identifier(params['callId'])
            check(call in pending and pending[call] is None, 'Missing start or repeated tool request.')
            raw = path.read_bytes()
            check(digest(raw) == trace['discovered'], 'Skill changed during the trial.')
            contents = [dict(type='inputText', text=raw.decode())]
            pending[call] = contents
            server.send(id=msg['id'], result=dict(contentItems=contents, success=True))
        elif method in ('item/started', 'item/completed'):
            item = params['item']
            check(params['threadId'] == thread and params['turnId'] == turn and
                  item['type'] in ('userMessage', 'agentMessage', 'reasoning', 'dynamicToolCall'),
                  'Unexpected session activity.')
            if item['type'] == 'agentMessage':
                key = (identifier(item['id']), item.get('phase'))
                check(answer is None and not pending and key[1] in ('commentary', 'final_answer'),
                      'Unexpected message or unfinished tool call.')
                if method == 'item/started':
                    check(message is None and key[0] not in messages, 'Overlapping or duplicate message.')
                    messages.add(key[0])
                    message, chunks = key, []
                else:
                    check(message == key and (not chunks or ''.join(chunks) == item['text']),
                          'Cannot verify message stream.')
                    message = None
                    if key[1] == 'final_answer':
                        answer = item['text']
            elif item['type'] == 'dynamicToolCall':
                check(message is None and answer is None, 'Tool activity during or after an answer.')
                call = identifier(item['id'])
                check(item.get('namespace') is None and item['tool'] == READ['name'] and path is not None,
                      'Unexpected tool activity.')
                if method == 'item/started':
                    check(item['status'] == 'inProgress' and call not in pending and call not in trace['reads'],
                          'Unexpected or duplicate tool start.')
                    pending[call] = None
                    continue
                check(item['status'] == 'completed' and item['success'] is True and
                      pending.get(call) is not None and item['contentItems'] == pending.pop(call),
                      'Cannot verify delivery of skill instructions.')
                trace['reads'].append(call)
                trace['loaded'] = trace['discovered']
        elif method == 'item/agentMessage/delta':
            check(params.get('threadId') == thread and params.get('turnId') == turn
                  and message is not None and params.get('itemId') == message[0]
                  and isinstance(params.get('delta'), str), 'Unexpected message delta.')
            chunks.append(params['delta'])
        elif method in ('account/updated', 'account/rateLimits/updated', 'remoteControl/status/changed'):
            check('threadId' not in params and 'turnId' not in params, 'Unexpected account event.')
        elif method == 'thread/started':
            check(params['thread']['id'] == thread, 'Unexpected new thread.')
        elif method in ('thread/status/changed', 'thread/settings/updated'):
            check(params.get('threadId') == thread and 'turnId' not in params, 'Unexpected thread.')
        elif method == 'turn/started':
            check(params['threadId'] == thread and params['turn']['id'] == turn, 'Unexpected turn.')
        elif method in ('item/reasoning/textDelta',
                        'item/reasoning/summaryTextDelta', 'item/reasoning/summaryPartAdded',
                        'thread/tokenUsage/updated', 'turn/moderationMetadata'):
            check(params.get('threadId') == thread and params.get('turnId') == turn,
                  'Unexpected notification source.')
        elif method == 'turn/completed':
            check(params['threadId'] == thread and params['turn']['id'] == turn and
                  params['turn']['status'] == 'completed' and not pending and answer and answer.strip(),
                  'Incomplete turn or missing answer.')
            # Close input and drain to EOF. A queued request or reroute invalidates the receipt.
            remaining, _ = signal.getitimer(signal.ITIMER_REAL)
            if remaining:
                signal.setitimer(signal.ITIMER_REAL, min(remaining, SHUTDOWN_SECONDS))
            server.process.stdin.close()
            complete = True
        else:
            raise ValueError('Unexpected session notification.')


def trial(server, work, space, model, prompt, trace):
    info = server.call('initialize', clientInfo=dict(name='skill-reader', version='1'),
                       capabilities=dict(experimentalApi=True))
    server.send(method='initialized', params={})
    path, found = discover(server, work)
    trace.update(host=platform.node(), version=info['userAgent'], model=model, effort='low',
                 source=str(path.relative_to(work)) if path else None, discovered=found,
                 loaded=None, reads=[], policy='explicit', prompt=prompt)
    policy = ('Answer the user directly. Skills are explicit only. Use read_skill when the user '
              'requests the listed skill by its $name. Otherwise answer without it. ')
    options = dict(model=model, allowProviderModelFallback=False, cwd=str(space), approvalPolicy='never',
                   sandbox='read-only', ephemeral=True, environments=[], isolatedDynamicTools=True,
                   dynamicTools=[READ] if path else [], baseInstructions=policy,
                   developerInstructions='Available skill: $'+path.parent.name if path else 'No skills available.')
    session = server.call('thread/start', **options)
    check(session.get('isolatedDynamicTools') is True and session['instructionSources'] == []
          and session['model'] == model and session['modelProvider'] == 'openai'
          and session['approvalPolicy'] == 'never' and session['thread']['ephemeral'] is True
          and session['sandbox'] == dict(type='readOnly', networkAccess=False),
          'Cannot confirm isolation or requested model.')
    thread = identifier(session['thread']['id'])
    result = server.call('turn/start', threadId=thread, effort=trace['effort'],
                         input=[dict(type='text', text=prompt, text_elements=[])])
    turn = identifier(result['turn']['id'])
    trace.update(thread=thread, turn=turn)
    answer = observe(server, thread, turn, path, trace)
    trace.update(answer=answer, forbidden=False)
    return {k: trace[k] for k in ('answer', 'discovered', 'loaded', 'forbidden')}


def run(account, model, prompt, trace):
    auth = account/'.codex/auth.json'
    check(auth.is_file(), 'Sign in to Codex with ChatGPT first.')
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp).resolve()
        space = scratch/'workspace'
        space.mkdir(mode=0o700)
        config = scratch/'home/.codex'
        config.mkdir(mode=0o700, parents=True)
        (config/'auth.json').symlink_to(auth)
        env = dict(HOME=str(config.parent), CODEX_HOME=str(config), TMPDIR=str(scratch), LANG='en_US.UTF-8',
                   PATH='/opt/homebrew/bin:/usr/bin:/bin', KSTACK_BLIND='1')
        cmd = [account/'.local/bin/codex', 'app-server', '--forced-login-method', 'chatgpt']
        with subprocess.Popen(cmd, cwd=space, env=env, text=True, stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as proc:
            try:
                result = trial(Server(proc), Path.cwd(), space, model, prompt, trace)
                check(proc.wait(timeout=SHUTDOWN_SECONDS) == 0, 'Codex exited unsuccessfully.')
                return result
            except BaseException:
                # The failed session has no pending writes to preserve.
                signal.alarm(0)
                proc.kill()
                raise


def main():
    check(os.environ.get('KSTACK_BLIND') == '1' and sys.flags.isolated, 'Run through kstack-check.')
    os.umask(0o077)
    account = Path(pwd.getpwuid(os.getuid()).pw_dir)
    root = account/'.local/state/kstack-check/traces'
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    evidence = root/(secrets.token_hex(16)+'.json')
    trace = {}

    def timeout(*_):
        raise TimeoutError('Codex turn timed out.')

    signal.signal(signal.SIGALRM, timeout)
    signal.alarm(480)
    try:
        result = run(account, os.environ['KSTACK_MODEL'], sys.stdin.read(), trace)
    except Exception as exc:
        trace['failure'] = str(exc) if type(exc) is ValueError else type(exc).__name__
        raise SystemExit('No verified answer. See private trace.') from None
    finally:
        signal.alarm(0)
        with evidence.open('x') as f:
            json.dump(trace, f)
    print(json.dumps(dict(result, evidence=str(evidence))))


if __name__ == '__main__':
    main()
