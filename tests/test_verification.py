"""Exercise public commands against throwaway projects. No network or model calls."""
import json
import os
from pathlib import Path
import subprocess
import shlex
import sys
import tempfile
import unittest

CHECK = Path(__file__).resolve().parents[1] / 'scripts/kstack-check'


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        self.env = dict(os.environ, HOME=tmp.name, GIT_CONFIG_NOSYSTEM="1",
                        GIT_CONFIG_GLOBAL=os.devnull, PRIVATE_VALUE="should-never-reach-driver")
        self.git('init', '-q', '-b', 'main')
        self.git('config', 'user.name', 'Hidden Builder')
        self.git('config', 'user.email', 'hidden@example.org')
        self.skill = '.agents/skills/sample'
        self.edit(self.skill + '/SKILL.md', 'old')
        self.edit('duration', '100')
        self.base = self.commit('initial')
        self.git('update-ref', 'refs/remotes/origin/main', self.base)
        self.git('symbolic-ref', 'refs/remotes/origin/HEAD', 'refs/remotes/origin/main')
        self.target = str(self.root/'main.git')
        self.git('clone', '-q', '--bare', '.', self.target)
        self.git('switch', '-qc', 'proposal')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.repo, env=self.env, text=True).strip()

    def edit(self, path, text):
        p = self.repo/path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self, subject):
        self.git('add', '.')
        self.git('commit', '-qm', subject)
        return self.git('rev-parse', 'HEAD')

    def run_cli(self, *args, ok=True, stdin=''):
        p = subprocess.run([sys.executable, CHECK, *args], input=stdin, cwd=self.repo,
                           env=self.env, text=True, capture_output=True)
        self.assertEqual(p.returncode, 0 if ok else 1, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def push(self, ok=True):
        tip = self.git('rev-parse', 'HEAD')
        row = f"refs/heads/proposal {tip} refs/heads/proposal {'0'*40}\n"
        return self.run_cli('pre-push', 'origin', self.target, stdin=row, ok=ok)


BRIEF = """Goal: positive duration
Principle: retain units
Evidence: negative sample
Simplicity: reuse the duration parser
Experiment: compare the same signed inputs
Check: run duration test
"""


class Verification(Project):
    def test_portable_instructions(self):
        text = self.run_cli('instructions')
        self.assertIn('software-factory', text)
        self.assertIn('Before your first decision', text)
        self.assertIn('KSTACK_BLIND', text)
        self.assertIn('kstack-check ready', text)
        self.assertLess(len(text), 1400)
        self.assertFalse((self.root/'.local/state/kstack-check').exists())
        self.env['KSTACK_BLIND'] = '1'
        self.run_cli('instructions', ok=False)

    def test_spelling_review_still_needs_both_votes(self):
        self.edit('README.md', '# Manual\n\nWe recieve one letter.\n')
        base = self.commit('add readme')
        self.edit('README.md', '# Manual\n\nWe receive one letter.\n')
        self.commit('fix spelling')
        common = ['--base',base]
        self.assertIn('automatic spelling brief', self.run_cli(*common, 'plan'))
        args = [*common,'review','--builder','oak','--reviewers','fir','elm']
        blank = self.root/'empty'
        blank.write_text('')
        self.run_cli(*args, '--brief',blank, ok=False)
        self.run_cli(*args)
        self.assertIn('pending', self.run_cli(*common, 'ready',ok=False))
        for name in ('fir','elm'):
            self.run_cli(*common,'vote',name,stdin=json.dumps(dict(verdict='approve',evidence='fixture')))
        self.run_cli(*common,'ready')
        packet = next((self.root/'.local/state/kstack-check/packets').glob('*/task.txt'))
        packet.write_text(packet.read_text()+'changed')
        self.run_cli(*common,'ready',ok=False)

    def test_spelling_review_sees_hidden_submodule_change(self):
        self.edit('README.txt', 'The word iss here.\n')
        base = self.commit('add readme')
        self.edit('README.txt', 'The word is here.\n')
        self.commit('fix spelling')
        self.assertIn('automatic spelling brief', self.run_cli('--base', base, 'plan'))
        self.git('config', 'diff.ignoreSubmodules', 'all')
        self.git('update-index', '--add', '--cacheinfo', '160000,'+base+',library')
        self.git('commit', '-qm', 'add submodule')
        self.assertNotIn('automatic spelling brief', self.run_cli('--base', base, 'plan'))

    def test_spelling_review_refuses_other_changes(self):
        old = 'We recieve one letter.\n'
        new = 'We receive one letter.\n'
        for name, before, after, extra in [
            ('README.md', old, 'We receive two letters.\n', None),
            ('README.md', old, new, 'config'),
            ('README.md', old, new, 'mode'),
            ('README.md', 'Allow read.\n', 'Allow write.\n', None),
            ('README.md', '~~~\n'+old+'~~~\n', '~~~\n'+new+'~~~\n', None),
            ('README.md', 'Use [link](recieve).\n', 'Use [link](receive).\n', None),
            ('AGENTS.md', old, new, None),
            ('README.md', old, new, 'perf'),
            ('code.py', old, new, None),
        ]:
            with self.subTest(name=name, after=after, extra=extra):
                self.git('switch','-q','--detach',self.base)
                self.edit(name, before)
                base = self.commit('before')
                self.edit(name, after)
                if extra == 'config':
                    self.edit('settings','public')
                if extra == 'mode':
                    (self.repo/name).chmod(0o755)
                self.commit('perf: test' if extra == 'perf' else 'after')
                self.run_cli('--base',base,'review','--builder','oak','--reviewers','fir','elm',ok=False)
        self.assertFalse((self.root/'.local/state/kstack-check/packets').exists())

    def test_brief_is_portable_and_required_for_both_paths(self):
        self.edit('duration', '90')
        self.commit('change duration')
        brief = self.root/'brief'
        blank = self.run_cli('brief')
        self.assertEqual(blank.splitlines(), [line.split(':')[0]+':' for line in BRIEF.splitlines()])
        brief.write_text(BRIEF)
        self.run_cli('brief', brief)
        for text in [blank, 'Just fix it.', BRIEF + 'Check: other', BRIEF.replace('negative sample', 'TBD'),
                     BRIEF.replace('run duration test', '   '), BRIEF.replace('signed inputs','signed inputs\nGoal: none'),
                     *[BRIEF.replace(line, '') for line in BRIEF.splitlines()]]:
            brief.write_text(text)
            for cmd in [('brief', brief), ('review','--brief', brief, '--builder','oak','--reviewers','fir','elm'),
                        ('split','--brief', brief,'--builders','ash','oak','--reviewers','fir','elm')]:
                with self.subTest(command=cmd[0],text=text):
                    self.run_cli(*cmd,ok=False)
        self.assertFalse((self.root/'.local/state/kstack-check/packets').exists())

    def test_stored_brief_cannot_change_between_build_and_comparison(self):
        task = self.split()
        a, b = self.proposal('alpha','left'), self.proposal('beta','right')
        folder = self.root/'.local/state/kstack-check/splits'/task
        path = folder/'task.json'
        original = json.loads(path.read_text())
        for text in ('No check', BRIEF.replace('positive duration','negative duration')):
            path.write_text(json.dumps(dict(original,brief=text)))
            self.run_cli('compare', task, a, b, ok=False)
            self.assertFalse((folder/'1').exists())
        path.write_text(json.dumps(original))
        self.run_cli('compare',task,a,b)

    def test_ready_rechecks_the_reviewed_task(self):
        self.edit('duration','90')
        self.commit('change duration')
        self.approve()
        self.run_cli('ready')
        packet = next((self.root/'.local/state/kstack-check/packets').glob('*/task.txt'))
        packet.write_text(packet.read_text().replace('positive duration','different brief'))
        self.assertIn('packet', self.run_cli('ready',ok=False))

    def test_blind_review(self):
        self.edit('duration', '90')
        self.commit('secret commit subject')
        self.push()
        self.assertIn('review', self.run_cli('ready', ok=False))
        brief = self.root/'brief'
        brief.write_text(BRIEF)
        start = ['review', '--brief', brief, '--builder', 'alpha', '--reviewers']
        self.run_cli(*start, 'Alpha', 'beta', ok=False)
        self.run_cli(*start, 'beta', 'BETA', ok=False)
        self.run_cli(*start, 'beta', 'gamma')
        packets = list((self.root/'.local/state/kstack-check/packets').glob('*/change.patch'))
        self.assertEqual(len(packets), 2)
        self.assertEqual(packets[0].read_bytes(), packets[1].read_bytes())
        # The single-build brief digest uses universal newlines on Windows.
        for path in packets:
            task = path.with_name('task.txt')
            task.write_bytes(task.read_text().replace('\n','\r\n').encode())
        for path in packets:
            prompt = path.with_name('task.txt').read_text()
            self.assertIn('Stop after the private handoff.', prompt)
            self.assertIn('Do not run kstack-check', prompt)
            self.assertIn('JSON', prompt)
            for field in ('"verdict"', '"evidence"', '"reproduce"'):
                self.assertIn(field, prompt)
        text = packets[0].read_text()
        self.assertIn('+90', text)
        for private in ['Hidden Builder', 'secret commit', self.base, 'alpha', 'beta', 'gamma']:
            self.assertNotIn(private, text)
        good = json.dumps({'verdict':'approve', 'evidence':'The new value is 90 and is positive.'})
        self.run_cli('vote', 'alpha', stdin=good, ok=False)
        self.run_cli('vote', 'beta', stdin=good[:-1]+',"extra":1e400}', ok=False)
        self.run_cli('vote', 'beta', stdin=good)
        self.run_cli('vote', 'beta', stdin=good, ok=False)
        pending = self.run_cli('ready', ok=False)
        self.assertNotIn('approve', pending)
        self.assertNotIn('positive', pending)
        self.run_cli('vote', 'gamma', stdin=good)
        self.run_cli('ready')
        self.edit('duration', '95')
        self.commit('new revision')
        self.run_cli('ready', ok=False)

    def test_skill_trials(self):
        self.edit(self.skill+'/SKILL.md', 'new')
        self.commit('update')
        self.assertIn('sample', self.push(False))
        cases = self.root/'cases'
        driver = self.root/'driver.py'
        cases.write_text(json.dumps([dict(prompt='use it', trigger=True, expected='yes'),
                                     dict(prompt='skip it', trigger=False, expected='no')]))
        driver.write_text("""import hashlib,json,os,sys
from pathlib import Path
assert 'PRIVATE_VALUE' not in os.environ
assert not Path('.git').exists()
skill=Path('.agents/skills/sample/SKILL.md')
h=hashlib.sha256(skill.read_bytes()).hexdigest() if skill.exists() else None
positive=sys.stdin.read()=='use it'
answer='yes' if positive and skill.exists() and skill.read_text()=='new' else 'no'
print(json.dumps(dict(answer=answer, discovered=h, loaded=h if positive else None,
                      evidence='Fixture read of local payload', forbidden=False)))
""")
        args = ['evaluate', self.skill, '--cases', cases, '--driver', driver, '--model', 'fixture']
        cases_good = cases.read_text()
        cases.write_text(json.dumps([json.loads(cases_good)[0]]))
        self.run_cli(*args, ok=False)
        cases.write_text(cases_good)
        self.run_cli(*args)
        self.assertEqual(json.loads(self.run_cli('factory'))['evaluations']['clean'], 2)
        self.push()
        self.edit(self.skill+'/guide.md', 'more')
        self.commit('new companion file')
        self.push(False)
        driver.write_text(driver.read_text().replace("=='new'", "!='missing'"))
        self.assertIn('current', self.run_cli(*args, ok=False))
        self.push(False)

    def test_perf(self):
        driver = self.root/'metric.py'
        driver.write_text("""from pathlib import Path
import json
print(json.dumps(dict(value=int(Path('duration').read_text()),units=1,input_sha256='a'*64,result='same output')))
""")
        self.edit('duration','90')
        self.commit('perf(map): make startup faster')
        self.assertIn('benchmark', self.push(False))
        args = ['bench', '--driver', driver, '--metric', 'latency_ms', '--min-pct', '5']
        self.run_cli(*args, ok=True)
        self.push()
        driver.write_text(driver.read_text().replace("'same output'", "Path('duration').read_text()"))
        self.run_cli(*args, ok=False)
        self.push(False)
        self.edit('duration','102')
        self.commit('follow-up')
        self.push(False)
        driver.write_text(driver.read_text().replace('result=Path(\'duration\').read_text()', 'result=True'))
        self.run_cli(*args, ok=False)
        self.push(False)

    def remote_with_default(self, branch, commit):
        url = str(self.root/'target.git')
        self.git('init', '-q', '--bare', '-b', branch, url)
        self.git('push', '-q', url, commit+':refs/heads/'+branch)
        return url

    def test_hook_checks_the_push_destination_even_with_stale_tracking_refs(self):
        url = self.remote_with_default('release', self.base)
        self.git('remote', 'add', 'origin', self.target)
        self.git('remote', 'set-url', '--push', 'origin', url)
        tip = self.proposal('topic', 'content')
        for ref in ('refs/remotes/origin/main', None):
            if ref is None:
                self.git('symbolic-ref', '--delete', 'refs/remotes/origin/HEAD')
            for head in (tip, '0'*40):
                with self.subTest(cached=ref, head=head):
                    row = f'refs/heads/topic {head} refs/heads/release {self.base}\n'
                    self.run_cli('pre-push','origin',url,stdin=row,ok=False)
        self.git('push', '-q', url, self.base+':refs/heads/main')
        row = f'refs/heads/topic {tip} refs/heads/main {self.base}\n'
        self.run_cli('pre-push','origin',url,stdin=row)
        self.run_cli('pre-push','origin',str(self.root/'missing'),stdin=row,ok=False)
        self.git('config','hook.kstack-check.command',shlex.join([sys.executable,str(CHECK),'pre-push']))
        self.git('config','hook.kstack-check.event','pre-push')
        push = subprocess.run(['git','push','-q','origin','topic:release'], text=True,
                              cwd=self.repo, env=self.env, capture_output=True)
        self.assertNotEqual(push.returncode, 0)
        self.assertIn('Missing independent review',push.stderr)
        self.assertEqual(self.git('--git-dir',url,'rev-parse','release'),self.base)
        self.git('--git-dir',url,'symbolic-ref','HEAD','refs/heads/missing')
        self.assertIn('Cannot identify', self.run_cli('pre-push','origin',url,stdin=row,ok=False))

    def test_relative_push_url_cannot_select_a_different_remote_by_name(self):
        self.git('init','-q','--bare','-b','release','target.git')
        self.git('push','-q','./target.git','main:release')
        self.git('remote','add','origin','target.git')
        self.git('remote','add','target.git',self.target)
        self.edit('duration', '102')
        self.git('commit','-qam','ordinary change')
        self.git('config','hook.kstack-check.command',shlex.join([sys.executable,str(CHECK),'pre-push']))
        self.git('config','hook.kstack-check.event','pre-push')
        push = subprocess.run(['git','push','-q','origin','HEAD:release'], text=True,
                              cwd=self.repo, env=self.env, capture_output=True)
        self.assertEqual(self.git('--git-dir','target.git','rev-parse','release'), self.base)
        self.assertNotEqual(push.returncode, 0)
        self.assertIn('Ambiguous push destination',push.stderr)
        self.git('remote','set-url','origin','./target.git')
        self.git('push','-q','origin','HEAD:topic')

    def test_compare_checks_each_builder_brief_before_spending_a_round(self):
        task = self.split()
        a = self.proposal('alpha','left')
        b = self.proposal('beta','right')
        root = self.root/'.local/state/kstack-check'
        for path in (root/'packets').glob('*/task.txt'):
            original = path.read_bytes()
            path.write_bytes(original.replace(b'run duration test', b'skip duration test'))
            self.assertIn('Builder packet',self.run_cli('compare',task,a,b,ok=False))
            path.unlink()
            self.assertIn('Builder packet',self.run_cli('compare',task,a,b,ok=False))
            path.write_bytes(original)
        self.assertFalse((root/'splits'/task/'1').exists())
        self.run_cli('compare',task,a,b)

    def test_platform_detects_untracked_inputs_hidden_by_user_settings(self):
        self.git('config','status.showUntrackedFiles','no')
        self.edit('test.py', 'from pathlib import Path\nassert Path("data/example").is_file()\n')
        self.commit('test reads a fixture')
        self.edit('data/example','untracked')
        out = self.root/'check.json'
        args = ['platform','--out',out,'--run','fixture','--',sys.executable,'test.py']
        self.assertIn('clean checkout',self.run_cli(*args,ok=False))
        self.assertFalse(out.exists())
        self.edit('.gitignore', 'data/example\n')
        self.commit('ignore the local fixture')
        self.assertIn('clean checkout',self.run_cli(*args,ok=False))
        self.assertFalse(out.exists())
        self.git('add','--force','data/example')
        self.commit('track the fixture')
        self.run_cli(*args)

    def test_platform_rejects_ignored_fixtures_inside_a_submodule(self):
        self.edit('.gitignore','fixture.txt\n')
        self.commit('ignore local data')
        module = str(self.root/'module')
        self.git('clone','-q','.',module)
        self.git('-c','protocol.file.allow=always','submodule','add','-q',module,'nested')
        self.commit('use module')
        out = self.root/'nested.json'
        args = ['platform','--out',out,'--run','nested','--',sys.executable,'-c',
                'from pathlib import Path; assert Path("nested/fixture.txt").is_file()']
        self.edit('nested/fixture.txt','local')
        self.assertIn('clean checkout',self.run_cli(*args,ok=False))
        self.assertFalse(out.exists())
        (self.repo/'nested/fixture.txt').unlink()
        self.run_cli('platform','--out',out,'--run','clean','--',sys.executable,'-V')
        self.git('submodule','deinit','-q','--','nested')
        out.unlink()
        self.edit('nested/fixture.txt','local')
        self.assertIn('clean checkout',self.run_cli(*args,ok=False))
        self.assertFalse(out.exists())
        (self.repo/'nested/fixture.txt').unlink()
        self.run_cli('platform','--out',out,'--run','empty','--',sys.executable,'-V')

    def test_real_push_preserves_existing_hooks(self):
        remote = str(self.root/'remote.git')
        self.git('init', '-q', '--bare', '-b', 'main', remote)
        self.git('remote', 'add', 'origin', remote)
        self.git('push', '-q', 'origin', 'main')
        self.git('config', 'hook.kstack-check.command', f'"{sys.executable}" "{CHECK}" pre-push')
        self.git('config', 'hook.kstack-check.event', 'pre-push')
        # A second hook must receive the same input, including all refs.
        hook = self.repo/'.git/hooks/pre-push'
        hook.write_text('#!/bin/sh\ncat >.git/hook-input\n')
        hook.chmod(0o755)
        self.edit('regular','ok')
        self.commit('docs: ordinary')
        self.git('push','-q','origin','proposal')
        self.assertIn('refs/heads/proposal', (self.repo/'.git/hook-input').read_text())
        self.edit(self.skill+'/extra.py','new')
        self.commit('docs: support code')
        p = subprocess.run(['git','push','-q','origin','proposal'], text=True, cwd=self.repo,
                           env=self.env, capture_output=True)
        self.assertNotEqual(p.returncode, 0, 'The real pre-push hook allowed a skill edit without evidence')
        self.assertIn('Missing or failed evidence',p.stderr)
        self.assertNotEqual(self.git('rev-parse','HEAD'),self.git('rev-parse','origin/proposal'))

    def test_nonstandard_skill_location(self):
        self.edit('pack/arbitrary/SKILL.md', 'user library')
        self.commit('pack')
        self.git('update-ref','refs/remotes/origin/main', self.git('rev-parse', 'HEAD'))
        self.edit('pack/arbitrary/guide.md', 'changed')
        self.commit('guide')
        self.push(False)

    def test_unsafe_or_missing_result(self):
        self.edit('duration', '90')
        self.commit('update\n\nPerformance-Claim: improve latency')
        self.push(False)
        driver = self.root/'metric.py'
        args = ['bench', '--driver', driver, '--metric', 'time', '--min-pct', '2']
        for value in ['-1','false','NaN','0']:
            driver.write_text(f"""print('{{"value":{value},"result":"same"}}')""")
            self.run_cli(*args, ok=False)
            self.push(False)

    def test_project_links_and_direct_default_branch(self):
        (self.repo/'link').symlink_to('duration')
        self.commit('symlink')
        self.git('update-ref','refs/remotes/origin/main',self.git('rev-parse','HEAD'))
        self.edit('duration','80')
        tip = self.commit('perf: known change')
        driver = self.root/'driver.py'
        driver.write_text("""import json
from pathlib import Path
print(json.dumps(dict(value=int(Path("link").read_text()),units=1,input_sha256='a'*64,result="same")))
""")
        self.run_cli('bench', '--metric', 'latency', '--min-pct', '5', '--driver', driver)
        self.push()
        row = f'refs/heads/proposal {tip} refs/heads/main {self.git("rev-parse", "origin/main")}\n'
        self.assertIn('review', self.run_cli('pre-push', 'origin', self.target, ok=False, stdin=row))
        (self.repo/'link').unlink()
        (self.repo/'link').symlink_to('../outside')
        self.commit('unsafe link')
        self.run_cli('bench', '--metric', 'latency', '--min-pct', '5', '--driver', driver, ok=False)

    def test_new_skill_and_no_skill_must_differ(self):
        self.edit('skills/fresh/SKILL.md','new')
        self.commit('feat: fresh')
        self.assertIn('skills/fresh', self.push(False))
        cases = self.root/'cases'
        cases.write_text(json.dumps([dict(prompt='start', trigger=True, expected='yes'),
                                     dict(prompt='skip', trigger=False, expected='no')]))
        driver = self.root/'driver.py'
        driver.write_text("""from pathlib import Path
import json, hashlib, sys
m=Path('.agents/skills/fresh/SKILL.md')
h=hashlib.sha256(m.read_bytes()).hexdigest() if m.exists() else None
asked=sys.stdin.read()=='start'
print(json.dumps(dict(loaded=h if asked else None,discovered=h,answer='yes' if asked else 'no',
                      evidence='fixture events', forbidden=False)))
""")
        args=['evaluate','skills/fresh','--cases',cases,'--driver',driver,'--model','fixture']
        self.assertIn('absent', self.run_cli(*args, ok=False))
        self.push(False)
        driver.write_text(driver.read_text().replace("if asked else 'no'", "if asked and h else 'no'"))
        self.run_cli(*args)
        self.push()

    def test_negative_or_incomplete_review_is_never_approval(self):
        self.edit('duration','1')
        self.commit('update')
        brief = self.root/'brief'
        brief.write_text(BRIEF)
        args=['review','--brief',brief,'--builder','alpha','--reviewers','one','two']
        self.run_cli(*args)
        self.run_cli('vote','one',stdin='{"verdict":"approve"}',ok=False)
        failure = dict(verdict='changes', evidence='failed assertion')
        for bad in [failure, dict(failure, reproduce='  '), dict(failure, reproduce=1)]:
            self.assertIn('reproduce', self.run_cli('vote','one',stdin=json.dumps(bad),ok=False))
        self.run_cli('vote','one',stdin=json.dumps(dict(failure, reproduce='Run duration test.')))
        self.run_cli(*args,ok=False)
        self.run_cli('vote','two',stdin='{"verdict":"approve","evidence":"tested"}')
        self.assertIn('failed assertion',self.run_cli('ready',ok=False))

    def test_user_install_is_additive(self):
        env = dict(self.env, GIT_CONFIG_GLOBAL=str(self.root/'.gitconfig'))
        def install():
            return subprocess.run([sys.executable, CHECK.with_name('install-checks.py')],
                                  cwd=self.repo, env=env, capture_output=True, text=True)
        self.git('config','core.hooksPath','.githooks')
        self.edit('.githooks/pre-push', '#!/bin/sh\nexit 0\n')
        (self.repo/'.githooks/pre-push').chmod(0o755)
        for _ in range(2):
            p = install()
            self.assertEqual(p.returncode, 0, p.stderr)
        hooks = subprocess.check_output(['git','hook','list','pre-push'], cwd=self.repo, env=env, text=True)
        self.assertEqual(hooks.count('kstack-verification'), 1)
        self.assertIn('hookdir', hooks)
        self.assertEqual(self.git('config','core.hooksPath'), '.githooks')
        driver = self.root/'.local/share/kstack-check/codex-driver.py'
        self.assertEqual(driver.read_bytes(), CHECK.with_name(driver.name).read_bytes())
        self.assertEqual(driver.stat().st_mode & 0o777, 0o600)
        guide = driver.with_name('verification.md')
        self.assertEqual(guide.read_bytes(), (CHECK.parents[1]/'docs'/guide.name).read_bytes())
        client = self.root/'.local/bin/kstack-check'
        self.edit('factory_scores.py', 'raise AssertionError()')
        result = subprocess.check_output([client,'factory'],cwd=self.repo,env=env,text=True)
        self.assertTrue(json.loads(result)['workflow'])
        driver.write_text('keep my driver')
        self.assertNotEqual(install().returncode, 0)
        self.assertEqual(driver.read_text(), 'keep my driver')
        driver.unlink()
        path = self.root/'.local/bin/kstack-check'
        path.write_text('custom')
        self.assertNotEqual(install().returncode, 0)
        self.assertEqual(path.read_text(), 'custom')

    def test_packet_contains_gitlink_change_without_submodule_history(self):
        self.git('-c','protocol.file.allow=always','submodule','add','-q',self.target,'nested')
        base = self.commit('add module')
        self.git('update-ref','refs/remotes/origin/main',base)
        self.edit('nested/duration','101')
        self.git('-C','nested','-c','user.name=Builder','-c','user.email=test@example.org',
                 'commit','-qam','private subject')
        self.commit('update module')
        self.git('config','diff.submodule','log')
        brief = self.root/'brief'
        brief.write_text(BRIEF)
        self.run_cli('review','--brief',brief,'--builder','oak','--reviewers','fir','elm')
        packet = next((self.root/'.local/state/kstack-check/packets').glob('*/change.patch'))
        self.assertNotIn('private subject',packet.read_text())
        self.assertIn('+Subproject commit '+self.git('-C','nested','rev-parse','HEAD'),packet.read_text())

    def test_binary_marker_in_text_is_not_binary(self):
        self.edit('guide.md', 'Binary files do not belong here.')
        self.commit('text')
        brief = self.root/'brief'
        brief.write_text(BRIEF)
        args=['review','--brief',brief,'--builder','a','--reviewers','b','c']
        self.run_cli(*args)
        (self.repo/'asset').write_bytes(b'bad\0binary')
        self.commit('binary')
        self.run_cli(*args,ok=False)

    def test_benchmark_named_skill_needs_separate_evidence(self):
        self.edit('benchmark/SKILL.md','new')
        self.edit('duration','60')
        self.commit('perf: check benchmark skill')
        driver = self.root/'metric.py'
        driver.write_text("""import json
from pathlib import Path
print(json.dumps(dict(value=int(Path('duration').read_text()),units=1,input_sha256='a'*64,result='same')))
""")
        self.run_cli('bench','--driver',driver,'--metric','ms','--min-pct','5')
        self.assertIn('skill', self.push(False))

    def test_rollback_cannot_use_proposed_tip_as_its_own_base(self):
        self.edit(self.skill+'/SKILL.md','changed')
        tip = self.commit('changed')
        row = f'refs/heads/main {self.base} refs/heads/main {tip}\n'
        self.run_cli('pre-push', 'origin', self.target, ok=False, stdin=row)

    def test_identifying_brief_rejected(self):
        self.edit('duration','1')
        self.commit('update')
        brief=self.root/'brief'
        for text in ['Builder: author-model', 'Previous verdict: approve', 'See hidden@example.org',
                     'Previous verdict was approve.', 'Previous review: approve',
                     'Previous review: changes', 'Previous review: inconclusive',
                     '{"verdict":"changes","evidence":"Wrong branch"}']:
            brief.write_text(BRIEF + text)
            self.run_cli('review','--builder','author-model','--reviewers','m1','m2','--brief',brief,ok=False)

        brief.write_text(BRIEF)
        self.run_cli('review','--builder','author-model','--reviewers','m1','m2','--brief',brief)

    def test_old_measurements_are_rejected(self):
        import hashlib
        self.edit('duration','30')
        tip = self.commit('perf: old format')
        state = self.root/'.local/state/kstack-check/runs'/self.base/tip
        state.mkdir(parents=True)
        receipt = state / (hashlib.sha256(b'benchmark').hexdigest()+'.json')
        receipt.write_text(json.dumps(dict(head=tip,base=self.base,name='benchmark',passed=True)))
        self.push(False)

    def test_empty_answers_cannot_create_a_win(self):
        self.edit(self.skill+'/SKILL.md', 'new')
        self.commit('changed')
        driver = self.root/'missing.py'
        driver.write_text("""import json,hashlib,sys
from pathlib import Path
p=Path('.agents/skills/sample/SKILL.md')
h=hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
prompt=sys.stdin.read()
answer=prompt if h and p.read_text()=='new' else ' '
print(json.dumps(dict(answer=answer,loaded=h if prompt=='go' else None, discovered=h,
                      forbidden=False,evidence='fixture')))
""")
        cases=self.root/'cases'
        cases.write_text(json.dumps([dict(prompt='go',trigger=True,expected='go'),
                                     dict(prompt='stop',trigger=False,expected='stop')]))
        self.run_cli('evaluate', self.skill,'--driver',driver,'--model','fixture','--cases',cases,ok=False)

    def test_shorter_workload_with_same_output_fails(self):
        self.edit('duration','25')
        self.commit('perf: test')
        driver = self.root/'workload.py'
        driver.write_text("""import json,hashlib
from pathlib import Path
items=[0]*int(Path('duration').read_text())
print(json.dumps(dict(value=len(items),result=sum(items),units=len(items),
                      input_sha256=hashlib.sha256(bytes(items)).hexdigest())))
""")
        self.run_cli('bench','--driver',driver,'--metric','elapsed','--min-pct','5',ok=False)
        self.push(False)

    def split(self):
        brief = self.root/'brief'
        brief.write_text(BRIEF)
        args = ['split', '--brief', brief, '--builders', 'oak', 'ash', '--reviewers']
        self.run_cli(*args, 'OAK', 'elm', ok=False)
        report = self.run_cli(*args, 'fir', 'elm')
        return report.splitlines()[0].split()[-1]

    def proposal(self, name, value):
        self.git('switch', '-qc', name, self.base)
        self.edit(name, value)
        return self.commit('hidden subject '+name)

    def test_competing_builds(self):
        task = self.split()
        root = self.root/'.local/state/kstack-check'
        briefs = list((root/'packets').glob('*/task.txt'))
        self.assertEqual(len(briefs), 2)
        self.assertEqual(briefs[0].read_bytes(), briefs[1].read_bytes())
        self.assertIn('Stop after the private handoff.', briefs[0].read_text())
        self.assertIn('Do not run kstack-check', briefs[0].read_text())
        a = self.proposal('speed', '100')
        b = self.proposal('count', '2')
        self.run_cli('compare', task, a, a, ok=False)
        self.run_cli('compare', task, a, b)
        packets = list((root/'packets').glob('*/A.patch'))
        self.assertEqual(len(packets), 2)
        votes = {}
        for path in packets:
            prompt = path.with_name('task.txt').read_text()
            self.assertIn('Stop after the private handoff.', prompt)
            self.assertIn('Do not run kstack-check', prompt)
            self.assertIn('JSON', prompt)
            for field in ('"A"', '"B"', '"verdict"', '"evidence"', '"reproduce"'):
                self.assertIn(field, prompt)
            for label in 'AB':
                patch = path.with_name(label+'.patch').read_text()
                for private in ['Hidden Builder','hidden subject',a,b,self.base,'oak','ash']:
                    self.assertNotIn(private, patch)
                votes[label] = dict(verdict='approve', evidence='Both checks passed.')
                if '+100' in patch:
                    votes[label] = dict(verdict='changes', evidence='Missing units.', reproduce='Run duration test.')
        good = json.dumps(votes)
        self.run_cli('vote','ash',stdin=good,ok=False)
        self.run_cli('vote','fir',stdin=good.replace('reproduce','missing'),ok=False)
        self.run_cli('vote','fir',stdin=good.replace('"A": {', '"A": {"extra":1e400,'),ok=False)
        self.run_cli('vote','fir',stdin=good)
        self.assertNotIn('units', self.run_cli('ready',ok=False))
        self.run_cli('vote','elm',stdin=good)
        self.run_cli('ready')
        self.git('switch', '-q', 'speed')
        self.assertIn('Missing units',self.run_cli('ready',ok=False))
        self.edit('speed','100 ms')
        fixed = self.commit('revised')
        self.run_cli('compare',task,fixed,b)
        self.run_cli('vote','fir',stdin=good)
        self.run_cli('vote','elm',stdin=good)
        self.edit('speed','101 ms')
        third = self.commit('third')
        self.assertIn('two rounds',self.run_cli('compare',task,third,b,ok=False))

    def test_failed_comparison_write_can_retry_the_same_round(self):
        task = self.split()
        a = self.proposal('alpha','left')
        b = self.proposal('beta','right')
        root = self.root/'.local/state/kstack-check'
        packets = set((root/'packets').iterdir())
        blocked = root/'runs'/self.base/b
        blocked.parent.mkdir(parents=True, exist_ok=True)
        blocked.write_text('preserve me')
        self.run_cli('compare',task,a,b,ok=False)
        self.assertEqual(blocked.read_text(),'preserve me')
        self.assertFalse((root/'splits'/task/'1').exists())
        self.assertFalse((blocked.parent/a/'review.json').exists())
        self.assertEqual(set((root/'packets').iterdir()),packets)
        blocked.unlink()
        self.run_cli('compare',task,a,b)
        self.assertTrue((root/'splits'/task/'1/round.json').is_file())

    def test_split_rejects_unfounded_or_identifying_briefs(self):
        brief = self.root/'brief'
        for text in ('Just build it.', BRIEF + 'Ask oak'):
            brief.write_text(text)
            self.run_cli('split','--brief',brief,'--builders','oak','ash','--reviewers','fir','elm',ok=False)

    def matrix(self, commit, failed=False):
        self.results[commit] = {os_name: dict(result='pass',run='test-'+os_name)
                                for os_name in ['linux','macos','windows']}
        if failed:
            self.results[commit]['windows']['result'] = 'fail'

    def land(self, *refs, ok=False, extra=()):
        path = self.root/'checks.json'
        path.write_text(json.dumps(self.results))
        return self.run_cli('land','--checks',path,*extra,*refs,ok=ok)

    def approve(self):
        brief = self.root/'brief'
        brief.write_text(BRIEF)
        self.run_cli('review','--builder','oak','--reviewers','fir','elm','--brief',brief)
        for reviewer in ('fir','elm'):
            self.run_cli('vote',reviewer,stdin='{"verdict":"approve","evidence":"Checked units."}')

    def test_land_requires_exact_matrix_and_reviews(self):
        self.results = {}
        a = self.proposal('speed','100')
        self.assertIn(a,self.land(a))
        self.matrix(self.base)
        self.matrix(a)
        del self.results[a]['windows']
        self.assertIn('windows',self.land(a,extra=['--require-windows']))
        self.assertIn('review',self.land(a))
        self.approve()
        self.assertIn(a,self.land(a,ok=True))
        self.assertIn('land',self.run_cli('pre-push','origin',self.target,ok=False,
            stdin=f'refs/heads/speed {a} refs/heads/main {self.base}\n'))
        self.edit('speed','101')
        new = self.commit('revised')
        self.assertIn(new,self.land(new))

    def test_land_defaults_to_linux_and_macos_and_honours_supplied_windows(self):
        self.results = {}
        tip = self.proposal('guide','updated')
        self.approve()
        self.matrix(tip)
        reports = self.results[tip]
        win = reports.pop('windows')
        self.assertNotIn('windows',self.land(tip,ok=True))
        for system in ('macos','linux'):
            job = reports.pop(system)
            self.assertIn(system,self.land(tip))
            reports[system] = job
        reports['windows'] = dict(result='pass',run=' ')
        self.assertIn('windows',self.land(tip))
        reports['windows'] = dict(result='fail',run='ci')
        self.assertIn('failed windows',self.land(tip))
        reports['windows'] = win
        self.land(tip,ok=True,extra=['--require-windows'])

    def test_land_respects_windows_policy_and_tracks_windows_files_across_renames(self):
        self.results = {}
        tip = self.proposal('guide','updated')
        self.approve()
        self.matrix(tip)
        del self.results[tip]['windows']
        self.git('config','kstack.requireWindows','true')
        self.assertIn('windows',self.land(tip))
        self.git('config','kstack.requireWindows','false')
        self.land(tip,ok=True)
        self.edit('install.CMD','setup')
        cmd = self.commit('installer')
        self.assertIn('windows',self.land(cmd))
        self.git('update-ref','refs/remotes/origin/main',cmd)
        self.git('mv','install.CMD','notes')
        moved = self.commit('move')
        self.assertIn('windows',self.land(moved))

    def test_land_requires_native_checks_for_windows_packages(self):
        self.results = {}
        for suffix in ('msix','MSIXbundle','appx','appxbundle'):
            tip = self.proposal('package.'+suffix,'build')
            self.matrix(tip)
            del self.results[tip]['windows']
            self.assertIn('windows',self.land(tip))

    def test_land_preserves_explicit_windows_requirement_when_splitting(self):
        self.results = {}
        a = self.proposal('left','a')
        b = self.proposal('right','b')
        tip = self.land(a,b).splitlines()[0].split()[1]
        for head in (a,b):
            self.matrix(head)
            del self.results[head]['windows']
        for system, flags in [('windows', []), ('linux', ['--require-windows'])]:
            self.matrix(tip)
            self.results[tip][system]['result'] = 'fail'
            output = self.land(a,b,extra=flags)
            for head in (a,b):
                self.assertIn('Check '+head+' windows',output)

    def test_land_isolates_a_failure_and_retests_survivors(self):
        self.results = {}
        a,b,c,d = [self.proposal(name,'ok') for name in ('alpha','beta','gamma','delta')]
        self.land(a,b,c,d)
        self.land(a,a)
        self.edit('local','keep')
        def pending(*refs):
            return next(s.split()[1] for s in self.land(*refs).splitlines() if s.startswith('Check '))
        abc = pending(a,b,c)
        self.assertEqual(abc, pending(a,b,c))
        self.matrix(abc,True)
        self.matrix(a)
        self.matrix(pending(b,c),True)
        self.matrix(b,True)
        self.matrix(c)
        report = self.land(a,b,c)
        self.assertIn('Return '+b,report)
        self.assertIn('Check '+pending(a,c),report)
        self.assertEqual(self.git('rev-parse','HEAD'),d)
        self.assertEqual((self.repo/'local').read_text(),'keep')
        self.assertEqual(self.git('rev-parse','main'),self.base)
        self.matrix(b)
        self.assertIn('interaction',self.land(b,c))

    def test_lander_only_pushes_the_checked_commit_to_a_disposable_remote(self):
        self.results = {}
        remote = str(self.root/'remote.git')
        self.git('init','-q','--bare','-b','main',remote)
        self.git('remote','add','origin',remote)
        self.git('push','-q','origin','main')
        a = self.proposal('speed','100')
        self.approve()
        self.matrix(a,True)
        self.land(a,extra=['--push'])
        self.assertEqual(self.git('--git-dir',remote,'rev-parse','main'),self.base)
        self.matrix(a)
        self.assertIn('hook',self.land(a,extra=['--push']))
        self.assertEqual(self.git('--git-dir',remote,'rev-parse','main'),self.base)
        self.git('config','hook.kstack-verification.event','pre-push')
        self.git('config','hook.kstack-verification.command','true')
        self.assertIn('hook',self.land(a,extra=['--push']))
        self.git('config','hook.kstack-verification.command',shlex.join([sys.executable,str(CHECK),'pre-push']))
        self.git('config','hook.kstack-verification.enabled','false')
        self.assertIn('hook',self.land(a,extra=['--push']))
        self.git('config','hook.kstack-verification.enabled','true')
        self.assertEqual(self.git('--git-dir',remote,'rev-parse','main'),self.base)
        self.land(a,ok=True,extra=['--push'])
        self.assertEqual(self.git('--git-dir',remote,'rev-parse','main'),a)

    def test_platform_records_real_result_and_refuses_dirty_inputs(self):
        import platform
        tip = self.proposal('speed','100')
        name = {'Linux':'linux','Darwin':'macos','Windows':'windows'}[platform.system()]
        for status in (0,1):
            output = self.root/f'job-{status}.json'
            args = ['platform','--out',output,'--run','test-run','--',sys.executable,
                    '-c',f'raise SystemExit({status})']
            self.run_cli(*args,ok=status==0)
            evidence = json.loads(output.read_text())
            self.assertEqual(evidence[tip][name]['result'], 'pass' if status == 0 else 'fail')
            self.run_cli('land',tip,'--checks',output,ok=False)
        self.run_cli('land',tip,'--checks',self.root/'job-0.json','--checks',self.root/'job-1.json',ok=False)
        self.edit('speed','200')
        report = self.root/'dirty.json'
        self.run_cli('platform','--out',report,'--run','job','--',sys.executable,'-V',ok=False)
        self.assertFalse(report.exists())

    def test_land_conflict_leaves_the_worktree_intact(self):
        self.results = {}
        self.edit('duration','101')
        one = self.commit('adjust')
        self.git('switch','-qc','other',self.base)
        self.edit('duration','102')
        two = self.commit('adjust again')
        self.matrix(one)
        self.matrix(two)
        self.assertIn('interaction',self.land(one,two))
        self.assertEqual(self.git('status','--porcelain'),'')

    def test_blind_sessions_cannot_read_evidence_or_land(self):
        self.env['KSTACK_BLIND'] = '1'
        report = self.root/'report.json'
        for cmd in [('plan',), ('land', 'HEAD', '--push'), ('vote','fir'),
                    ('platform', '--out', report, '--run', 'job', '--', sys.executable, '-V')]:
            self.assertIn('coordinator',self.run_cli(*cmd,ok=False))
        self.assertFalse(report.exists())

    def test_approved_batch_needs_its_own_final_review(self):
        self.results = {}
        a = self.proposal('speed','100')
        self.approve()
        b = self.proposal('count','2')
        self.approve()
        tip = self.land(a,b).splitlines()[0].split()[1]
        self.matrix(tip)
        self.assertIn('review',self.land(a,b))
        self.git('switch','--quiet','--detach',tip)
        self.approve()
        self.assertIn(tip,self.land(a,b,ok=True))

    def test_landing_permit_cannot_recreate_a_missing_branch(self):
        tip = self.proposal('speed','100')
        self.approve()
        ticket = self.root/'.local/state/kstack-check/test-run/permit'
        ticket.parent.mkdir()
        ticket.write_text(json.dumps([self.base,tip,'refs/heads/main']))
        self.env['KSTACK_LAND'] = str(ticket)
        for previous in ('0'*40,self.base):
            dest = 'refs/heads/main' if previous != self.base else 'refs/heads/other'
            row = f'refs/heads/speed {tip} {dest} {previous}\n'
            self.assertIn('permit',self.run_cli('pre-push','origin',self.target,stdin=row,ok=False))
        row = f'refs/heads/speed {tip} refs/heads/main {self.base}\n'
        remote = str(self.root/'remote.git')
        self.git('init','-q','--bare','-b','other',remote)
        self.git('remote','add','origin',remote)
        self.git('push','-q','origin','main','main:other')
        self.assertIn('Target moved',self.run_cli('pre-push','origin',remote,stdin=row,ok=False))
        self.git('--git-dir',remote,'symbolic-ref','HEAD','refs/heads/main')
        self.run_cli('pre-push','origin',remote,stdin=row)
        self.assertFalse(ticket.exists())
        self.run_cli('pre-push','origin',remote,stdin=row,ok=False)
