"""Independent fixtures. The archived comparison is not a test input here."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from matching.bridge import LAUNCHER
from matching.inputs import load_case, read
from matching.report import save
from matching.candidates import retrieve
from matching.decisions import decide
from matching.payload import request
from run import execute, load_config
from verify import verify
from stability import compare_run
from test_decisions import binder, letter


class PipelineTests(TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.cfg = self.root/'source.json'
        save(self.cfg, dict(baseline='independent', formal='saved', rounds={'trial':'text'}))
        self.config = load_config(self.cfg)
        self.args = SimpleNamespace(config=self.cfg, rounds=None, ids=None, mode='flash', replay=None,
                                    view='auto', launcher=LAUNCHER)

    def fixture(self, name, key, text='u ≤ v.', expr='u ≤ v'):
        folder = self.root/'saved'/name
        nl = dict(id=name, sentences=[dict(id='premise', prefix='', blocks=[
            dict(id='test', text=text, role='conclusion')])], relations=[])
        outer = [dict(binder=binder(k,k),type_tree=dict(references=[])) for k in ['u','v']]
        raw = dict(id=name,view='original',root=key,formula=key,external_components=outer,
                   blocks=[letter(key,expr,'LE.le',['u','v'])],relations=[])
        save(self.root/'text'/(name+'.json'),nl)
        save(folder/'structure.json',dict(id=name,natural_language=text))
        save(folder/'conclusion/conclusion.json',raw)
        return folder

    def run_cli(self):
        before = set((self.root/'runs').glob('*'))
        with redirect_stdout(StringIO()):
            code=execute(self.args,output_root=self.root)
        [directory] = set((self.root/'runs').glob('*')) - before
        return code,directory

    def test_independent_ids_and_renaming(self):
        for pid,key in [('trial_alpha','Tau'),('project-42','Lambda')]:
            self.fixture(pid,key)
            case=load_case(self.config,pid,'trial')
            candidates=retrieve(case)
            fixed=decide(case,candidates)
            self.assertEqual(fixed[0]['targets'],[key])
            self.assertIsNone(request(case,candidates,fixed))
            with self.assertRaisesRegex(ValueError,'展开视图'):
                load_case(self.config,pid,'trial','expanded')

    def test_reversed_formula_is_not_selected(self):
        self.fixture('new','Target',expr='v ≤ u')
        case=load_case(self.config,'new','trial')
        self.assertFalse(decide(case,retrieve(case)))

    def test_build_uses_returned_run_without_formal_config(self):
        self.fixture('fresh','Goal')
        save(self.cfg,dict(baseline='example',rounds={'trial':'text'},project='lean'))
        opts=dict(build_formal=True,project=None,timeout=90,unfold=[],ids=['fresh'])
        vars(self.args).update(opts)
        generated=self.root/'saved'
        with patch('formal_pipeline.run_pipeline.build',return_value=generated) as build, \
                patch('formal_pipeline.validate_run.validate',return_value=True) as validate:
            code,folder=self.run_cli()
        build.assert_called_once_with(project=self.root/'lean',ids=['fresh'],timeout=90,unfold=[])
        validate.assert_called_once_with(generated)
        self.assertEqual(code,0)
        self.assertEqual(read(folder/'manifest.json')['formal'],str(generated))

    def test_build_failure_never_uses_the_old_tree(self):
        self.fixture('existing','K')
        vars(self.args).update(build_formal=True,project=self.root,timeout=90,unfold=[])
        for generated in (None, self.root/'saved'):
            with patch('formal_pipeline.run_pipeline.build',return_value=generated), \
                    patch('formal_pipeline.validate_run.validate',return_value=False), \
                    patch('run.load_case') as load, self.assertRaises(ValueError):
                self.run_cli()
            load.assert_not_called()

    def test_tree_cycle_is_rejected(self):
        path=self.fixture('cyclic','Top')/'conclusion/conclusion.json'
        data=read(path)
        data['blocks'][0].update(kind='forall',body_root='Top',body_formula='Top')
        save(path,data)
        with self.assertRaisesRegex(ValueError,'循环'):
            load_case(self.config,'cyclic','trial')

    def test_mismatched_source_is_rejected(self):
        folder=self.fixture('bad','K')
        save(folder/'structure.json',dict(id='bad',natural_language='u = v.'))
        with self.assertRaisesRegex(ValueError,'原文'):
            load_case(self.config,'bad','trial')

    def test_forward_external_dependency(self):
        path=self.fixture('forward','Y')/'conclusion/conclusion.json'
        raw=read(path)
        raw['external_components'][0]['type_tree']['references']=['v']
        save(path,raw)
        with self.assertRaisesRegex(ValueError,'外层'):
            load_case(self.config,'forward','trial')

    def test_multiple_occurrences_have_distinct_paths(self):
        path=self.fixture('repeat','Y')/'conclusion/conclusion.json'
        raw=read(path)
        raw.update(root='relation',formula='and(Y, Y)',
                   relations=[dict(id='relation',kind='and',within=None,args=['Y','Y'])])
        raw['blocks'][0]['occurrences'].append(dict(node_id='goal.elsewhere'))
        save(path,raw)
        case=load_case(self.config,'repeat','trial')
        self.assertEqual(case['views']['original']['catalog']['Y']['paths'],['goal.Y','goal.elsewhere'])
        raw['blocks'][0]['occurrences'][1]['node_id']='goal.Y'
        save(path,raw)
        with self.assertRaisesRegex(ValueError,'路径'):
            load_case(self.config,'repeat','trial')

    def test_role_conflict_survives_context(self):
        self.fixture('weird','K')
        path=self.root/'text'/'weird.json'
        nl=read(path)
        nl['relations']=[dict(id='one',within='test',kind=None,args=['test']),
                         dict(id='two',within=None,kind='not',args=['one'])]
        save(path,nl)
        case=load_case(self.config,'weird','trial')
        self.assertTrue(case['nl']['warnings'])
        self.assertEqual(case['nl']['relations'],nl['relations'])

    def test_full_run_avoids_model_and_records_repeated_runs(self):
        self.fixture('custom-case','Fresh')
        with patch('run.Flash.call') as client:
            code,first=self.run_cli()
            self.assertEqual(code,0)
            code,second=self.run_cli()
            client.assert_not_called()
        self.assertNotEqual(first,second)
        self.assertEqual(read(self.root/'latest.json')['run'],second.name)
        self.assertEqual(read(first/'manifest.json')['totals']['program'],1)
        self.assertIn('Fresh',(first/'review.html').read_text(encoding='utf-8'))
        self.assertTrue((first/'trial/custom-case/report.md').exists())

    def test_error_isolation_and_model_fallback(self):
        self.fixture('invalid','P')
        save(self.root/'text/invalid.json',dict(id='mismatch'))
        self.fixture('valid','P',text='Consider the eligible pairs.')
        with patch('run.Flash.call',side_effect=TimeoutError('synthetic interruption')):
            code,out=self.run_cli()
        self.assertEqual(code,2)
        self.assertTrue((out/'trial/invalid/failure.log').exists())
        self.assertTrue((out/'trial/valid/failure.log').exists())
        self.assertEqual(read(out/'manifest.json')['totals']['undetermined'],1)
        self.assertIn('没有产生可计数',(out/'report.md').read_text(encoding='utf-8'))

    def test_prompt_is_fixed_for_the_batch(self):
        for name in ('first','second'):
            self.fixture(name,'Y',text='Some property holds.')
        local=self.root/'prompt.md'
        save(local,'batch version')
        def reply(req, log):
            save(local,'next version')
            return '{"matches":[{"blocks":["test"],"targets":["Y"],"reason":"eligible","remaining":"","status":"matched"}]}'
        with patch('run.PROMPT',local), patch('run.Flash.call',side_effect=reply):
            code,out=self.run_cli()
        self.assertEqual(code,0)
        for name in ('first','second'):
            self.assertEqual(read(out/'trial'/name/'request.json')['task'],'batch version')
        self.assertEqual((out/'prompt.md').read_text(encoding='utf-8'),'batch version')

    def test_replay_and_independent_consistency_checks(self):
        self.fixture('topic','Goal',text='Some property holds.')
        raw='{"matches":[{"blocks":["test"],"targets":["Goal"],"reason":"visible","remaining":"","status":"matched"}]}'
        with patch('run.Flash.call',return_value=raw) as client:
            code,source=self.run_cli()
            self.assertEqual(code,0)
            self.args.mode='replay'
            self.args.replay=source
            code,copied=self.run_cli()
            self.assertEqual(code,0)
            client.assert_called_once()
        self.assertEqual(verify(copied,source)['groups'],1)
        path=copied/'trial/topic/result.json'
        stored=read(path)
        stored['matches'][0]['locations'][0]['paths']=['fake']
        save(path,stored)
        with self.assertRaisesRegex(ValueError,'位置'):
            verify(copied)

    def test_verify_stale_summary(self):
        self.fixture('other','T')
        _,folder=self.run_cli()
        self.assertEqual(verify(folder)['counts']['program'],1)
        table=read(folder/'correspondence.json')
        table['entries']=[]
        save(folder/'correspondence.json',table)
        with self.assertRaisesRegex(ValueError,'对应总表'):
            verify(folder)

    def test_identical_requests_can_have_different_states(self):
        self.fixture('variant','P',text='Some property holds.')
        cfg=read(self.cfg)
        cfg['rounds']['other']='text'
        save(self.cfg,cfg)
        first='{"matches":[{"blocks":["test"],"targets":["P"],"reason":"visible","remaining":"","status":"matched"}]}'
        second=first.replace('matched','partial').replace('"remaining":""','"remaining":"hidden"')
        with patch('run.Flash.call',side_effect=[first,second]):
            code,folder=self.run_cli()
        self.assertEqual(code,0)
        stats=compare_run(folder)
        self.assertEqual(stats['1:1']['different_states'],1)
        [out]=read(folder/'stability.json')['requests']
        self.assertTrue(out['identical_request'])
        self.assertTrue(out['same_groups_and_targets'])
        self.assertFalse(out['same_with_states'])
