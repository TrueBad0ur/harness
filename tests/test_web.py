import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from harness.engine import fit_context
from harness.agent import Tools
from harness.store import Store


class PolicyTest(unittest.TestCase):
    def tool(self, root, handler, writable=True, scope='.'):
        definition = [dict(name=handler, handler=handler, description=handler,
                           scope=scope, enabled=True)]
        return Tools(root, definition, writable=writable)

    def test_script_chmod_and_file_operations_stay_in_scope(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            scope = root / 'project'
            scope.mkdir()
            (scope / 'hello.sh').write_text('#!/bin/sh\nprintf "hello:%s" "$1"\n')
            chmod = self.tool(root, 'chmod', scope='project')
            self.assertIn('0750', chmod.execute('chmod', {'path': 'hello.sh', 'mode': '750'}))
            run = self.tool(root, 'run_script', scope='project')
            output = run.execute('run_script', {'path': 'hello.sh', 'arguments': 'world'})
            self.assertIn('hello:world', output)
            append = self.tool(root, 'append_file', scope='project')
            append.execute('append_file', {'path': 'note.txt', 'content': 'one\n'})
            append.execute('append_file', {'path': 'note.txt', 'content': 'two\n'})
            self.assertEqual((scope / 'note.txt').read_text(), 'one\ntwo\n')
            copy = self.tool(root, 'copy_path', scope='project')
            copy.execute('copy_path', {'source': 'note.txt', 'destination': 'copy.txt'})
            move = self.tool(root, 'move_path', scope='project')
            move.execute('move_path', {'source': 'copy.txt', 'destination': 'moved.txt'})
            replace = self.tool(root, 'replace_text', scope='project')
            replace.execute('replace_text', {'path': 'moved.txt', 'old': 'two', 'new': 'three'})
            self.assertEqual((scope / 'moved.txt').read_text(), 'one\nthree\n')
            checksum = self.tool(root, 'sha256', scope='project')
            self.assertEqual(len(checksum.execute('sha256', {'path': 'moved.txt'}).split()[0]), 64)
            tree = self.tool(root, 'tree', scope='project')
            self.assertIn('moved.txt', tree.execute('tree', {'path': '.', 'max_depth': '2'}))
            delete = self.tool(root, 'delete_path', scope='project')
            delete.execute('delete_path', {'path': 'moved.txt'})
            self.assertFalse((scope / 'moved.txt').exists())
            with self.assertRaises(ValueError):
                run.execute('run_script', {'path': '../outside.sh', 'arguments': ''})

    def test_http_request_and_readonly_filter(self):
        class Response(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers.get('Content-Length', '0')))
                self.send_response(201)
                self.end_headers()
                self.wfile.write(b'received:' + body)
            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(('127.0.0.1', 0), Response)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                request = self.tool(root, 'http_request')
                result = request.execute('http_request', {
                    'url': f'http://127.0.0.1:{server.server_port}/demo',
                    'method': 'POST', 'body': 'payload'})
                self.assertIn('HTTP 201', result)
                self.assertIn('received:payload', result)
                definitions = [dict(name=name, handler=name, description=name,
                                    scope='.', enabled=True)
                               for name in ['read_file', 'chmod', 'http_request', 'run_script']]
                readonly = Tools(root, definitions, writable=False)
                self.assertEqual([s['function']['name'] for s in readonly.schemas], ['read_file'])
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_alias_scope_and_readonly(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'notes').mkdir()
            (root / 'notes' / 'fact.txt').write_text('42')
            defs = [dict(name='open_note', handler='read_file', description='Read notes',
                         scope='notes', enabled=True),
                    dict(name='save_note', handler='write_file', description='Save notes',
                         scope='notes', enabled=True)]
            tools = Tools(root, defs, writable=False)
            self.assertEqual(tools.execute('open_note', {'path': 'fact.txt'}), '42')
            with self.assertRaises(ValueError):
                tools.execute('open_note', {'path': '../private.txt'})
            with self.assertRaises(ValueError):
                tools.execute('save_note', {'path': 'fact.txt', 'content': 'changed'})
            self.assertNotIn('save_note', [t['function']['name'] for t in tools.schemas])
            self.assertEqual((root / 'notes/fact.txt').read_text(), '42')


class ContextTest(unittest.TestCase):
    def test_current_turn_overflow_is_reported(self):
        messages = [{'role': 'system', 'content': 'rules'}, {'role': 'user', 'content': 'large'}]
        with self.assertRaises(ValueError):
            fit_context(messages, 320, 100, lambda m: 500)

    def test_old_turn_is_removed_as_a_unit(self):
        old = [{'role': 'user', 'content': 'old'},
               {'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'x'}]},
               {'role': 'tool', 'tool_call_id': 'x', 'content': 'result'},
               {'role': 'assistant', 'content': 'done'}]
        messages = [{'role': 'system', 'content': 'rules'}, *old,
                    {'role': 'user', 'content': 'new'}]
        fitted, count, dropped = fit_context(messages, 320, 100, lambda m: len(m) * 40)
        self.assertEqual(fitted, [messages[0], messages[-1]])
        self.assertEqual(dropped, 1)
        self.assertEqual(count, 80)
        self.assertEqual(len(messages), 6)


class LocalizationAssetsTest(unittest.TestCase):
    def test_english_default_and_persistent_locale_theme_controls(self):
        web = Path(__file__).resolve().parents[1] / 'app' / 'harness' / 'web'
        html = (web / 'index.html').read_text(encoding='utf-8')
        script = (web / 'app.js').read_text(encoding='utf-8')
        style = (web / 'style.css').read_text(encoding='utf-8')
        self.assertIn('<html lang="en">', html)
        self.assertIn('id="language-toggle"', html)
        self.assertIn('id="theme-toggle"', html)
        self.assertIn("const translations = {", script)
        self.assertIn("localStorage.getItem('harness-language')", script)
        self.assertIn("localStorage.getItem('harness-theme')", script)
        self.assertIn(':root[data-theme="dark"]', style)


class StoreTest(unittest.TestCase):
    def test_defaults_and_legacy_default_profile_are_english(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'db'
            store = Store(path)
            profile = store.profiles()[0]
            self.assertEqual(profile['config']['name'], 'File assistant')
            self.assertEqual(store.create_session('agent', profile['id'])['title'], 'New chat')
            profile['config']['name'] = 'Файловый помощник'
            store.save_profile(profile['config'], profile['id'])
            store.db.close()
            reopened = Store(path)
            self.assertEqual(reopened.profiles()[0]['config']['name'], 'File assistant')
            reopened.db.close()

    def test_delete_session_removes_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            profile = store.profiles()[0]
            session = store.create_session('chat', profile['id'])
            job = store.submit(session['id'], 'hello')
            with self.assertRaises(ValueError):
                store.delete_session(session['id'])
            store.claim()
            store.finish(job['id'], 'complete', [{'role': 'user', 'content': 'hello'}])
            store.delete_session(session['id'])
            with self.assertRaises(KeyError):
                store.session(session['id'])
            self.assertEqual(store.db.execute('SELECT count(*) FROM events').fetchone()[0], 0)
            self.assertEqual(store.db.execute('SELECT count(*) FROM jobs').fetchone()[0], 0)
            store.db.close()

    def test_delete_profile_protects_references_and_last_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            original = store.profiles()[0]
            with self.assertRaises(ValueError):
                store.delete_profile(original['id'])
            extra = store.save_profile(original['config'])
            session = store.create_session('agent', extra['id'])
            with self.assertRaises(ValueError):
                store.delete_profile(extra['id'])
            store.delete_session(session['id'])
            store.delete_profile(extra['id'])
            self.assertEqual(len(store.profiles()), 1)
            store.db.close()

    def test_job_uses_submission_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            profile = store.profiles()[0]
            session = store.create_session('agent', profile['id'])
            job = store.submit(session['id'], 'read only after this job')
            profile['config']['writable'] = False
            store.save_profile(profile['config'], profile['id'])
            self.assertTrue(store.job(job['id'])['config']['writable'])
            self.assertFalse(store.profiles()[0]['config']['writable'])
            store.db.close()

    def test_persistence_and_serial_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'state.sqlite3'
            store = Store(path)
            profile = store.profiles()[0]
            a = store.create_session('agent', profile['id'])
            b = store.create_session('chat', profile['id'])
            first = store.submit(a['id'], 'remember 42')
            second = store.submit(b['id'], 'hello')
            self.assertEqual(store.claim()['id'], first['id'])
            self.assertIsNone(store.claim())
            store.finish(first['id'], 'complete', [{'role': 'user', 'content': 'remember 42'},
                                                 {'role': 'assistant', 'content': 'OK'}])
            self.assertEqual(store.claim()['id'], second['id'])
            store.db.close()
            reopened = Store(path)
            self.assertEqual(reopened.session(a['id'])['messages'][-1]['content'], 'OK')
            self.assertEqual(reopened.job(second['id'])['status'], 'error')
            reopened.db.close()

    def test_same_session_cannot_queue_two_turns(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            session = store.create_session('agent', store.profiles()[0]['id'])
            store.submit(session['id'], 'one')
            with self.assertRaises(ValueError):
                store.submit(session['id'], 'two')
            store.db.close()


if __name__ == '__main__':
    unittest.main()
