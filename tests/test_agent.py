import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness.agent import Tools, run_agent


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
                with self.subTest(name=name, args=args):
                    with self.assertRaises(ValueError):
                        tools.execute(name, args)
            self.assertEqual(outside.read_text(), 'secret')

    def test_file_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = Tools(Path(tmp))
            tools.execute('write_file', {'path': 'report.md', 'content': 'Hello'})
            self.assertEqual(tools.execute('read_file', {'path': 'report.md'}), 'Hello')
            self.assertIn('report.md', tools.execute('list_files', {'path': '.'}))


class LoopTest(unittest.TestCase):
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
            with patch('harness.agent.complete', return_value=response):
                with self.assertRaises(RuntimeError):
                    run_agent('loop', root, 'http://unused', 2, root / 'trace.jsonl')


if __name__ == '__main__':
    unittest.main()
