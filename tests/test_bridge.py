import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from matching.bridge import ApprovalRequired, Flash, classify, unpack
from matching.report import save
from run import infer


class ModelTest(TestCase):
    def test_job_contract_and_nonce(self):
        client = Flash()
        client.proc = Mock()
        waiting = '⏳ 正在执行\njob_id: sample-xyz\n'
        final = ('✅ 回答好了。验证码:SAMPLE-OK\n\nDeepSeek 的回答:\n────────────\n'
                 '```json\n{"matches":[]}\n```\n\n[deepseek: mock | 4 in / 3 out]\n'
                 '────────────\n\n附上验证码。')
        client.rpc = Mock(side_effect=[{'content':[dict(type='text',text=t)]} for t in (waiting,waiting,final)])
        events = []
        result = unpack(client.call({'task':'synthetic'},events.append))
        self.assertEqual(result['nonce'], 'SAMPLE-OK')
        self.assertEqual(result['reply'],{'matches':[]})
        self.assertEqual([e['status'] for e in events],['running','running','done'])
        for call in client.rpc.call_args_list[1:]:
            self.assertEqual(call.args[1]['name'],'deepseek_agent_poll')
            args=call.args[1]['arguments']
            self.assertEqual(args['job_id'],'sample-xyz')
            self.assertTrue(20 <= args['wait_seconds'] <= 40)

    def test_direct_no_invented_nonce(self):
        self.assertEqual(unpack('{"matches":[]}\n\n[deepseek: mock]')['nonce'],None)
        with self.assertRaises(json.JSONDecodeError):
            unpack('draft {"matches":[]} more text')
        with self.assertRaises(ValueError):
            unpack('⏳ ...\njob_id: token-xyz\n')

    def test_typesetting_slashes_only_in_evidence(self):
        raw = r'{"matches":[{"blocks":["part"],"targets":["K"],"reason":"\omega \leq u","remaining":"\theta"}]}'
        parsed = unpack(raw)
        row = parsed['reply']['matches'][0]
        self.assertEqual(row['reason'],r'\omega \leq u')
        self.assertEqual(row['remaining'],r'\theta')
        self.assertEqual(parsed['repairs'],3)
        self.assertEqual(unpack(r'{"reason":"\\omega"}')['repairs'],0)
        with self.assertRaises(ValueError):
            unpack(r'{"targets":["\omega"]}')
        with self.assertRaises(ValueError):
            unpack(r'{"reason":"incomplete\omega"')

    def test_no_approval_bypass(self):
        with self.assertRaisesRegex(ApprovalRequired,'批准'):
            classify('⏸ 等待批准')
        for issue in ('❌ terminal error','⛔ cancelled'):
            with self.assertRaisesRegex(RuntimeError,issue):
                classify(issue)

    def test_replay_must_be_same_request(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
            path=Path(temp)
            args=SimpleNamespace(mode='replay',replay=path)
            bridge=Mock()
            req={'task':'one','files':'{}'}
            save(path/'test/request.json',req)
            save(path/'test/response.txt','{"matches":[]}')
            _,response,errors=infer(path/'same',req,args,bridge,'test')
            self.assertEqual(response,{'matches':[]})
            self.assertFalse(errors)
            _,response,errors=infer(path/'changed',dict(req,task='two'),args,bridge,'test')
            self.assertTrue(errors)
            self.assertIsNone(response)
            self.assertTrue((path/'changed/failure.log').is_file())
            bridge.call.assert_not_called()

    def test_model_failure_keeps_log(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
            path=Path(temp)
            args=SimpleNamespace(mode='flash')
            bridge=Mock()
            bridge.call.side_effect=TimeoutError('synthetic failure')
            _,result,errors=infer(path,{'task':'demo'},args,bridge,'test')
            self.assertIsNone(result)
            self.assertIn('synthetic failure',errors[0])
            self.assertTrue((path/'failure.log').is_file())
            self.assertTrue((path/'events.jsonl').is_file())

    def test_resume_only_for_missing_response(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as temp:
            path=Path(temp)
            args=SimpleNamespace(mode='resume',replay=path)
            req={'task':'test','files':'{}'}
            save(path/'example/request.json',req)
            bridge=Mock()
            bridge.call.return_value='{"matches":[]}'
            info,_,errors=infer(path/'new',req,args,bridge,'example')
            self.assertFalse(errors)
            self.assertEqual(info['mode'],'flash')
            save(path/'example/response.txt','{"matches":[]}')
            info,_,errors=infer(path/'reuse',req,args,bridge,'example')
            self.assertFalse(errors)
            self.assertEqual(info['mode'],'replay')
            info,_,errors=infer(path/'mismatch',dict(req,task='changed'),args,bridge,'example')
            self.assertTrue(errors)
            self.assertEqual(bridge.call.call_count,1)
