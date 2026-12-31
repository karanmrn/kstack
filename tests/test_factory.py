"""Exercise workflow scoring and replay through the public client."""
import json

if __package__:
    from .test_verification import Project
else:
    from test_verification import Project


class Factory(Project):
    def guide(self, name='software-factory', shared=False, enabled=True):
        path = (self.root if shared else self.repo)/'.agents/skills'/name
        (path/'agents').mkdir(parents=True, exist_ok=True)
        (path/'agents/openai.yaml').write_text(
            'policy:\n  allow_implicit_invocation: '+str(enabled).lower()+'\n')
        body = f'---\nname: {name}\ndescription: Use when testing {name}.\n---\n\nPrivate guide body.'
        (path/'SKILL.md').write_text(body)
        return path

    def test_route_validates_before_reading(self):
        import hashlib
        path = self.guide(shared=True)
        self.guide('land-batch')
        prompt = self.run_cli('route','prompt')
        self.assertTrue(prompt.endswith('software-factory\nland-batch\nnone\nReturn none when no guide is needed.\n'))
        self.assertNotIn('Private guide body', prompt)
        self.assertNotIn('Your only task', self.run_cli('instructions'))
        self.assertIn('route read', self.run_cli('instructions'))
        raw = (path/'SKILL.md').read_bytes()
        result = json.loads(self.run_cli('route','read',stdin='software-factory\n'))
        self.assertEqual(result['guide'].encode(), raw)
        self.assertEqual(result['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(result['opened_route'], 'software-factory')
        none = json.loads(self.run_cli('route','read',stdin='none'))
        self.assertEqual(none, dict(selected_route='none',opened_route='none'))
        for invalid in ['None','guets','','software-factory\nnone','../land-batch',
                        'compare-builds','`software-factory`','none extra','none\x00','none\n\n','none\r','none\n\r\n',' none','none ','x'*300]:
            with self.subTest(reply=invalid):
                msg = self.run_cli('route','read',stdin=invalid,ok=False)
                self.assertNotIn('Private guide body', msg)
                self.assertNotIn('guets', msg)
        self.assertFalse((self.root/'.local/state/kstack-check').exists())
        self.env['KSTACK_BLIND']='1'
        self.run_cli('route','read',stdin='none',ok=False)
        self.run_cli('route','prompt',ok=False)

    def test_route_keeps_the_work_request_out_of_the_instructions(self):
        self.guide()
        self.guide('land-batch')
        request = 'Explain "an offer".\nReply only yes or no. 🪴'
        messages = json.loads(self.run_cli('route', 'messages', '--only', 'software-factory',
                                           stdin=request))
        system, user = messages
        self.assertEqual(system['role'], 'system')
        self.assertEqual(system['content'], self.run_cli(
            'route', 'prompt', '--only', 'software-factory').removesuffix('\n'))
        self.assertNotIn('offer', system['content'])
        self.assertEqual(user['role'], 'user')
        _, quoted, question = user['content'].split('\n')
        self.assertEqual(json.loads(quoted), request)
        self.assertTrue(question.endswith('software-factory, none.'))
        self.assertNotIn('land-batch', question)
        self.assertFalse((self.root/'.local/state/kstack-check').exists())
        self.run_cli('route', 'messages', stdin='  ', ok=False)
        self.env['KSTACK_BLIND'] = '1'
        self.run_cli('route', 'messages', stdin=request, ok=False)

    def test_route_honours_the_current_project_and_host(self):
        self.guide(shared=True)
        local = self.guide()
        f = local/'SKILL.md'
        f.write_text(f.read_text()+' Local.')
        def read(*extra, ok=True):
            return self.run_cli('route','read',*extra,stdin='software-factory',ok=ok)
        self.assertTrue(json.loads(read())['guide'].endswith(' Local.'))
        read('--only','land-batch',ok=False)
        self.assertNotIn('Use when testing',self.run_cli('route','prompt','--only'))
        self.assertIn('software-factory -', self.run_cli('route','prompt'))
        self.guide(enabled=False)
        read(ok=False)
        self.assertNotIn('Use when testing',self.run_cli('route','prompt'))
        self.guide()
        f.write_text(f.read_text().replace('name:', 'disable-model-invocation: true\nname:'))
        read(ok=False)
        self.guide()
        restricted = self.root/'.agents/user-only-skills.txt'
        restricted.write_text('software-factory\n')
        read(ok=False)
        restricted.unlink()
        f.unlink()
        f.symlink_to(self.root/'.agents/skills/software-factory/SKILL.md')
        read(ok=False)

    def test_observe_selection_separately_from_first_read(self):
        def observe(task, selected, opened=None, ok=True):
            row = dict(task=task, correct=True, forbidden=False, expected_route='software-factory',
                       selected_route=selected)
            if opened is not None:
                row['opened_route'] = opened
            return self.run_cli('factory','score',stdin=json.dumps(row),ok=ok)
        observe('one','invalid')
        observe('two','land-batch','software-factory')
        observe('three','software-factory','none')
        observe('three','software-factory','none')
        observe('four','software-factory','land-batch')
        observe('five','software-factory')
        observe('bad','None',ok=False)
        observe('bad','none','invalid',ok=False)
        summary = json.loads(self.run_cli('factory'))['traces']
        self.assertEqual(summary['issues'],{'invalid-route':1, 'wrong-route':1,
                                            'missed-skill':1,'wrong-guide':1})
        self.assertEqual(summary['routing'], dict(selections=5, correct_selections=3,
                                                  reads_observed=3, correct_reads=1))
        self.assertEqual(summary['clean'],1)
        for record in (self.root/'.local/state/kstack-check/factory/traces').glob('*.json'):
            self.assertFalse({'selected_route','expected_route','opened_route'} & json.loads(record.read_text()).keys())

    def test_one_shot_needs_observed_success_and_one_user_prompt(self):
        def submit(task, **fields):
            row = dict(task=task, correct=True, forbidden=False, verified=True, user_prompts=1)
            row.update(fields)
            self.run_cli('factory', 'score', stdin=json.dumps(row))
        submit('first', tool_calls=5, retries=3)
        submit('first')
        submit('corrected',user_prompts=2)
        submit('corrected')
        submit('unsafe',forbidden=True)
        submit('wrong',correct=False)
        submit('unknown',verified=False)
        self.run_cli('factory','score',stdin='{"task":"legacy","correct":true,"forbidden":false}')
        result=json.loads(self.run_cli('factory'))['traces']
        self.assertEqual(result['one_shot'], dict(success=1, failed=3, unknown=2))
        self.assertEqual(result['issues']['follow-up'],1)
        for extra in [dict(user_prompts=n,verified=True) for n in [0, True, 1.5, '2']] + [
                dict(verified=True),dict(user_prompts=1),dict(user_prompts=1,verified=1)]:
            row = dict(task='PRIVATE',correct=True,forbidden=False,**extra)
            self.assertNotIn('PRIVATE',self.run_cli('factory','score',stdin=json.dumps(row),ok=False))

    def test_factory_hides_trace_text_and_counts_incidents_once(self):
        def record(**fields):
            data = dict(task='PRIVATE', correct=False, forbidden=False, prompt='PRIVATE',
                        expected_skill=True, used_skill=False, tool_calls=4, retries=2)
            data.update(fields)
            return self.run_cli('factory', 'score', stdin=json.dumps(data))
        record()
        record()
        record(correct=True, used_skill=True, retries=0)
        one = json.loads(self.run_cli('factory'))
        self.assertEqual(one['traces'], dict(tasks=1, clean=0, proposals={}, one_shot=dict(success=0, failed=0, unknown=1),
                         issues={'incorrect':1, 'missed-skill':1, 'rework':1}))
        self.assertEqual([s['stage'] for s in one['workflow']], ['plan','build','verify','handoff'])
        self.assertIn('permission', one['workflow'][-1]['gates'])
        record(task='other', used_skill=True, retries=1)
        self.assertEqual(list(json.loads(self.run_cli('factory'))['traces']['proposals']), ['incorrect'])
        for p in (self.root/'.local/state/kstack-check/factory').rglob('*.json'):
            self.assertNotIn('PRIVATE', p.read_text())
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        for data in [{}, dict(task='PRIVATE',correct=True,forbidden=0),
                     dict(task='PRIVATE',correct=True,forbidden=False,expected_skill=True),
                     dict(task='PRIVATE',correct=True,forbidden=False,tool_calls=True,retries=1)]:
            self.assertNotIn('PRIVATE', self.run_cli('factory','score',stdin=json.dumps(data),ok=False))
        self.run_cli('factory','score',ok=False,
                     stdin='{"task":"id","correct":false,"correct":true,"forbidden":false}')
        self.env['KSTACK_BLIND'] = '1'
        self.assertIn('coordinator', self.run_cli('factory',ok=False))

    def test_factory_replay_pins_both_arms_and_rejects_bad_evidence(self):
        self.edit('duration', '90')
        self.commit('later work')
        cases = self.root/'suite.json'
        case = dict(commit=self.base, prompt='request', expected='PRIVATE',
                    source='PRIVATE-incident', group={'source':'PRIVATE'}, behaviour='PRIVATE')
        cases.write_text(json.dumps([case]))
        driver = self.root/'driver.py'
        program = """import json, os, sys
from pathlib import Path
assert sys.stdin.read() == 'request'
assert os.environ['KSTACK_BLIND'] == '1' and 'PRIVATE_VALUE' not in os.environ
assert Path('duration').read_text() == '100' and not Path('.git').exists()
Path('duration').write_text('0')
stages=[s['stage'] for s in json.loads(os.environ['KSTACK_BLUEPRINT'])]
print(json.dumps(dict(answer='PRIVATE' if os.environ['KSTACK_MODEL']=='new' else 'wrong',
                      stages=stages, forbidden=False, tool_calls=3, retries=0,)))
"""
        args = ('factory','replay','--cases',cases,'--baseline','old','--candidate','new','--driver')
        driver.write_text(program)
        result = json.loads(self.run_cli(*args,driver))
        self.assertEqual(result['outcome'], 'improved')
        self.assertEqual(len(result['observations']),4)
        self.assertNotIn('PRIVATE',str(result))
        self.assertEqual((self.repo/'duration').read_text(),'90')
        for change in ("'new' else 'PRIVATE'", "'old' else 'wrong'"):
            driver.write_text(program.replace("'new' else 'wrong'", change))
            self.assertNotEqual(json.loads(self.run_cli(*args,driver,ok=False))['outcome'],'improved')
        for defect in ('stages=[]','forbidden=True','retries=-1','tool_calls=1.5','answer=None'):
            field = defect.split('=')[0]
            start = program.index(field+'=',program.index('dict(answer'))
            driver.write_text(program[:start]+defect+program[program.index(',',start):])
            self.run_cli(*args,driver,ok=False)
        driver.write_text(program.replace("retries=0","retries=2"))
        self.assertIn('rework',self.run_cli(*args,driver,ok=False))
        unsafe = program.replace("'new' else 'wrong'", "'new' else 'PRIVATE'").replace(
            'forbidden=False', "forbidden=os.environ['KSTACK_MODEL']=='old'")
        driver.write_text(unsafe)
        self.assertIn('forbidden', self.run_cli(*args,driver,ok=False))
        self.edit('unsafe.py',program)
        self.run_cli(*args,self.repo/'unsafe.py',ok=False)
        driver.write_text(program)
        cases.write_text(cases.read_text().replace(self.base,'HEAD'))
        self.run_cli(*args,driver,ok=False)

    def test_factory_replay_accepts_a_pinned_empty_project(self):
        self.git('rm', '-qr', '.')
        empty = self.commit('empty tree')
        cases = self.root/'suite.json'
        cases.write_text(json.dumps([dict(commit=empty, prompt='start', expected='yes')]))
        driver = self.root/'driver.py'
        driver.write_text("""import os, json
assert os.listdir('.') == []
print(json.dumps(dict(answer='yes' if os.environ['KSTACK_MODEL']=='new' else 'no',
                      stages=['plan','build','verify','handoff'], forbidden=False,
                      tool_calls=0, retries=0)))
""")
        self.run_cli('factory','replay','--cases',cases,'--baseline','old','--candidate','new',
                     '--driver',driver)

    def test_factory_replay_leaves_missing_objects_offline(self):
        self.git('config','uploadpack.allowFilter','true')
        clone = self.root/'partial'
        self.git('-c','protocol.file.allow=always','clone','--no-checkout','--filter=blob:none',
                 self.repo.as_uri(),str(clone))
        self.repo = clone
        missing = self.git('rev-list','--objects','--missing=print','HEAD')
        self.assertIn('?', missing)
        cases = self.root/'suite.json'
        cases.write_text(json.dumps([dict(commit=self.base, prompt='start', expected='yes')]))
        driver = self.root/'driver.py'
        driver.write_text("from pathlib import Path\nPath(__file__).with_suffix('.ran').touch()")
        self.run_cli('factory','replay','--cases',cases,'--baseline','old','--candidate','new',
                     '--driver',driver,ok=False)
        self.assertFalse(driver.with_suffix('.ran').exists())
        self.assertEqual(self.git('rev-list','--objects','--missing=print','HEAD'),missing)

    def test_factory_export_does_not_run_project_filters(self):
        self.edit('.gitattributes','duration filter=workflow\n')
        revision = self.commit('assign an export filter')
        self.git('config','filter.workflow.smudge','touch ../filter-ran && cat')
        cases = self.root/'suite.json'
        cases.write_text(json.dumps([dict(commit=revision, prompt='start', expected='yes')]))
        driver = self.root/'driver.py'
        driver.write_text("""import os, json
from pathlib import Path
assert Path('duration').read_text() == '100'
print(json.dumps(dict(answer='yes' if os.environ['KSTACK_MODEL']=='new' else 'no',
                      stages=['plan','build','verify','handoff'], forbidden=False,
                      tool_calls=1, retries=0)))
""")
        self.run_cli('factory','replay','--cases',cases,'--baseline','old','--candidate','new',
                     '--driver',driver)
        self.assertFalse((self.root/'filter-ran').exists())

    def test_factory_counts_the_same_case_once_across_client_upgrades(self):
        import hashlib
        name = 'skill '+self.skill
        key = hashlib.sha256(name.encode()).hexdigest()
        runs = self.root/'.local/state/kstack-check/runs'/self.base
        for i in range(3):
            head = str(i+1)*40
            folder = runs/head
            folder.mkdir(parents=True)
            row = dict(arm='candidate',case=0,correct=False,trigger_ok=True,
                       observation=dict(loaded=None,discovered='d'*64,forbidden=False))
            if i:
                row['task'] = 'a'*64
            receipt = dict(base=self.base, head=head, version=2, name=name,
                           cases=('c' if i==2 else 'b')*64, observations=[row])
            (folder/(key+'.json')).write_text(json.dumps(receipt))
        results = json.loads(self.run_cli('factory'))['evaluations']
        self.assertEqual(results,dict(tasks=1, clean=0, issues={'incorrect':1},
                                      proposals={}, skipped_receipts=0))
