import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness.agent import Tools, complete, run_agent
from harness.engine import token_count


class ToolsTest(unittest.TestCase):
    def test_workspace_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'workspace'
            root.mkdir()
            outside = Path(tmp) / 'secret.txt'
            outside.write_text('secret')
            (root / 'escape').symlink_to(outside)
            tools = Tools(root)
            for name, args in [
                ('read_file', {'path': '../secret.txt'}),
                ('read_file', {'path': str(outside)}),
                ('read_file', {'path': 'escape'}),
                ('write_file', {'path': '../secret.txt', 'content': 'changed'}),
            ]:
                with self.subTest(name=name, args=args), self.assertRaises(ValueError):
                    tools.execute(name, args)
            self.assertEqual(outside.read_text(), 'secret')

    def test_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = Tools(Path(tmp))
            tools.execute('write_file', {'path': 'report.md', 'content': 'Hello'})
            self.assertEqual(tools.execute('read_file', {'path': 'report.md'}), 'Hello')
            self.assertIn('report.md', tools.execute('list_files', {'path': '.'}))


class LoopTest(unittest.TestCase):
    def test_complete_uses_configured_model_id(self):
        response = io.BytesIO(json.dumps({'choices': [{'finish_reason': 'stop', 'message': {
            'role': 'assistant', 'content': 'ok'}}]}).encode())
        with patch('urllib.request.urlopen', return_value=response) as urlopen:
            self.assertEqual(complete('http://model/v1', [{'role': 'user', 'content': 'hi'}],
                                      tools=[], settings={'model_connection': {'model': 'qwen-custom'},
                                                          '_api_key': 'test-token'})['content'], 'ok')
        payload = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(payload['model'], 'qwen-custom')
        self.assertEqual(urlopen.call_args.args[0].headers['Authorization'], 'Bearer test-token')

    def test_external_openai_payload_omits_llama_cpp_extensions(self):
        response = io.BytesIO(json.dumps({'choices': [{'finish_reason': 'stop', 'message': {
            'role': 'assistant', 'content': 'ok'}}]}).encode())
        with patch('urllib.request.urlopen', return_value=response) as urlopen:
            complete('https://provider.example/v1', [{'role': 'user', 'content': 'hi'}], tools=[],
                     settings={'model_connection': {'model': 'remote'}, '_llama_extensions': False})
        payload = json.loads(urlopen.call_args.args[0].data)
        for key in ['top_k', 'seed', 'chat_template_kwargs']:
            self.assertNotIn(key, payload)

    def test_token_count_uses_bearer_auth_for_template_and_tokenize(self):
        responses = [io.BytesIO(b'{"prompt":"hello"}'), io.BytesIO(b'{"tokens":[1,2]}')]
        with patch('urllib.request.urlopen', side_effect=responses) as urlopen:
            self.assertEqual(token_count('http://model/v1', [{'role': 'user', 'content': 'hi'}], [], 'test-token'), 2)
        self.assertEqual([call.args[0].headers['Authorization'] for call in urlopen.call_args_list],
                         ['Bearer test-token', 'Bearer test-token'])

    def test_external_token_count_falls_back_without_llama_cpp_endpoints(self):
        with patch('urllib.request.urlopen', side_effect=AssertionError('must not call llama.cpp endpoints')):
            count = token_count('https://provider.example/v1', [{'role': 'user', 'content': 'hello'}], [],
                                llama_extensions=False)
        self.assertGreater(count, 0)

    def test_external_token_estimate_is_not_raw_utf8_bytes(self):
        count = token_count('https://provider.example/v1', [{'role': 'user', 'content': 'x' * 9000}], [],
                            llama_extensions=False)
        self.assertGreater(count, 2500)
        self.assertLess(count, 4000)

    def test_tool_result_returns_to_model(self):
        responses = [
            {'role': 'assistant', 'content': None, 'tool_calls': [
                {'id': 'call1', 'type': 'function', 'function': {
                    'name': 'read_file', 'arguments': '{"path":"facts.txt"}'}}]},
            {'role': 'assistant', 'content': 'The answer is 42.'},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'facts.txt').write_text('42')
            with patch('harness.agent.complete', side_effect=responses) as complete:
                run_agent('question', root, 'http://unused', 3, root / 'trace.jsonl')
            messages = complete.call_args.args[1]
            self.assertIn({'role': 'tool', 'tool_call_id': 'call1', 'content': '42'}, messages)

    def test_step_limit_is_failure(self):
        response = {'role': 'assistant', 'content': None, 'tool_calls': [
            {'id': 'call1', 'type': 'function', 'function': {
                'name': 'list_files', 'arguments': '{"path":"."}'}}]}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch('harness.agent.complete', return_value=response), self.assertRaises(RuntimeError):
                run_agent('loop', root, 'http://unused', 2, root / 'trace.jsonl')


if __name__ == '__main__':
    unittest.main()
