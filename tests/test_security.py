import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness.agent import Tools
from harness.engine import Worker, default_config
from harness.store import Store


class SecurityTest(unittest.TestCase):
    def test_sql_metacharacters_are_stored_as_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'state.sqlite3')
            profile = store.profiles()[0]
            session = store.create_session('agent', profile['id'])
            payload = "x'); DROP TABLE profiles; --"
            job = store.submit(session['id'], payload)
            self.assertEqual(store.job(job['id'])['prompt'], payload)
            self.assertEqual(len(store.profiles()), 1)
            self.assertEqual(store.db.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
            store.db.close()

    def test_event_payload_is_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'state.sqlite3')
            session = store.create_session('agent', store.profiles()[0]['id'])
            job = store.submit(session['id'], 'hello')
            with self.assertRaisesRegex(ValueError, '64 KiB'):
                store.event(job['id'], 'oversized', {'content': 'x' * 65536})
            store.db.close()

    def test_dangerous_root_and_large_url_operations_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'file.txt').write_text('safe')
            definitions = [dict(name=name, handler=name, description=name,
                                scope='.', enabled=True)
                           for name in ['copy_path', 'move_path', 'delete_path', 'http_request']]
            tools = Tools(root, definitions)
            for name in ['copy_path', 'move_path']:
                with self.assertRaisesRegex(ValueError, 'scope root'):
                    tools.execute(name, {'source': '.', 'destination': 'other'})
            with self.assertRaisesRegex(ValueError, 'scope root'):
                tools.execute('delete_path', {'path': '.'})
            with self.assertRaisesRegex(ValueError, '4096'):
                tools.execute('http_request', {
                    'url': 'https://example.com/' + 'x' * 4096,
                    'method': 'GET', 'body': ''})

    def test_stream_events_contain_only_new_text(self):
        class FakeStore:
            def __init__(self):
                self.events = []

            def session(self, _sid):
                return {'messages': []}

            def job(self, _jid):
                return {'cancel_requested': False}

            def event(self, _jid, kind, data):
                self.events.append((kind, data))

            def finish(self, *_args, **_kwargs):
                pass

        store = FakeStore()
        job = dict(id=1, session_id='s', prompt='hello', mode='chat', config=default_config())

        def complete(_endpoint, _messages, _schemas, _config, on_delta):
            on_delta('first')
            on_delta(' second')
            return {'role': 'assistant', 'content': 'first second'}

        with tempfile.TemporaryDirectory() as tmp, \
                patch('harness.engine.token_count', return_value=1), \
                patch('harness.engine.complete', side_effect=complete):
            Worker(store, Path(tmp), 'http://model/v1').process(job)

        deltas = [data['content'] for kind, data in store.events if kind == 'delta']
        self.assertEqual(deltas, ['first', ' second'])


if __name__ == '__main__':
    unittest.main()
