import http.client
import json
import os
import shutil
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from harness import agent
from harness.agent import Tools
from harness.model_connection import endpoint_allowed
from harness.store import Store
from harness import server as server_module


class AuthAndIsolationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.users_dir = self.root / 'users'
        self.patch = patch.object(server_module, 'USERS_WORKSPACE', self.users_dir)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        credentials = patch.dict(os.environ, {'ADMIN_USERNAME': 'root', 'ADMIN_PASSWORD': 'rootpass'})
        credentials.start()
        self.addCleanup(credentials.stop)
        self.store = Store(self.root / 'db')
        self.server = server_module.WebServer(('127.0.0.1', 0), server_module.Handler)
        self.server.store = self.store
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.store.db.close)

    def request(self, method, path, body=None, cookie=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        headers = {'Content-Type': 'application/json'}
        if cookie:
            headers['Cookie'] = cookie
        connection.request(method, path, json.dumps(body) if body is not None else None, headers)
        response = connection.getresponse()
        data = json.loads(response.read() or b'{}')
        return response.status, data, response.getheader('Set-Cookie') or ''

    def login(self, username, password):
        status, data, cookie = self.request('POST', '/api/auth/login',
                                           {'username': username, 'password': password})
        self.assertEqual(status, 200, data)
        return cookie.split(';', 1)[0]

    def test_api_requires_auth_and_login_sets_cookie(self):
        status, _, _ = self.request('GET', '/api/state')
        self.assertEqual(status, 401)
        self.store.create_user('alice', 'secret', 'user')
        cookie = self.login('alice', 'secret')
        status, state, _ = self.request('GET', '/api/state', cookie=cookie)
        self.assertEqual(status, 200)
        self.assertEqual(state['user']['username'], 'alice')
        self.assertEqual(state['timezone'], 'Europe/Moscow')
        self.assertEqual(len(state['profiles']), 1)
        status, _, _ = self.request('GET', '/api/users', cookie=cookie)
        self.assertEqual(status, 403)

    def test_users_are_isolated(self):
        alice = self.store.create_user('alice', 'secret', 'user')
        self.store.create_user('bob', 'secret', 'user')
        profile = self.store.profiles(alice['id'])[0]
        session = self.store.create_session('agent', profile['id'], user_id=alice['id'])
        cookie = self.login('alice', 'secret')
        status, data, _ = self.request('GET', f'/api/sessions/{session["id"]}', cookie=cookie)
        self.assertEqual(status, 200)
        cookie_bob = self.login('bob', 'secret')
        status, _, _ = self.request('GET', f'/api/sessions/{session["id"]}', cookie=cookie_bob)
        self.assertEqual(status, 404)
        status, state, _ = self.request('GET', '/api/state', cookie=cookie_bob)
        self.assertEqual(state['sessions'], [])

    def test_non_admin_cannot_delete_users(self):
        self.store.create_user('alice', 'secret', 'user')
        bob = self.store.create_user('bob', 'secret', 'user')
        cookie = self.login('alice', 'secret')
        status, data, _ = self.request('DELETE', f'/api/users/{bob["id"]}', cookie=cookie)
        self.assertEqual(status, 403, data)
        self.assertIsNotNone(self.store.user(bob['id']))

    def test_admin_creates_updates_and_deletes_users(self):
        cookie = self.login('root', 'rootpass')
        status, created, _ = self.request('POST', '/api/users', {'username': 'carol', 'password': 'pass', 'role': 'user'}, cookie)
        self.assertEqual(status, 201, created)
        status, updated, _ = self.request('POST', f'/api/users/{created["id"]}',
                                          {'password': 'changed', 'role': 'admin'}, cookie)
        self.assertEqual((status, updated['role']), (200, 'admin'))
        self.assertNotIn('password_hash', json.dumps(updated))
        status, _, _ = self.request('DELETE', f'/api/users/{created["id"]}', cookie=cookie)
        self.assertEqual(status, 200)
        self.assertIsNone(self.store.user(created['id']))

    def test_password_change_revokes_existing_sessions(self):
        admin = self.login('root', 'rootpass')
        created = self.store.create_user('dave', 'old-pass', 'user')
        user_cookie = self.login('dave', 'old-pass')
        status, _, _ = self.request('POST', f'/api/users/{created["id"]}', {'password': 'new-pass'}, admin)
        self.assertEqual(status, 200)
        status, _, _ = self.request('GET', '/api/state', cookie=user_cookie)
        self.assertEqual(status, 401)

    def test_admin_cannot_delete_or_demote_self(self):
        admin = self.store.users()[0]
        cookie = self.login('root', 'rootpass')
        status, data, _ = self.request('DELETE', f'/api/users/{admin["id"]}', cookie=cookie)
        self.assertEqual(status, 409, data)
        status, data, _ = self.request('POST', f'/api/users/{admin["id"]}',
                                       {'role': 'user'}, cookie)
        self.assertEqual(status, 400, data)
        self.assertEqual(self.store.user(admin['id'])['role'], 'admin')

    def test_forwarded_host_is_accepted_for_the_origin_check(self):
        allowed = {'127.0.0.1'}
        self.assertIsNone(server_module.request_policy(
            '127.0.0.1:18109', 'https://harness.example.com', allowed_hosts=allowed,
            forwarded_host='harness.example.com'))
        self.assertEqual(server_module.request_policy(
            '127.0.0.1:18109', 'https://evil.example', allowed_hosts=allowed,
            forwarded_host='harness.example.com')[0], 403)

    def bundle(self):
        config = self.store.profiles()[0]['config']
        return {
            'version': 1,
            'profiles': [{'id': 'p1', 'config': config}],
            'sessions': [{'id': 's1', 'title': 'Imported session', 'mode': 'chat', 'profile_id': 'p1',
                          'messages': [], 'updated': 1, 'kind': 'legit', 'brief': {}}],
            'jobs': [{'id': 1, 'session_id': 's1', 'prompt': 'test', 'mode': 'chat', 'config': {},
                      'status': 'complete', 'created': 1, 'started': 2}],
            'events': [{'id': 1, 'job_id': 1, 'kind': 'done', 'data': {}, 'created': 3, 'tampered': True}],
            'approvals': [],
        }

    def test_database_import_is_per_user_and_preserves_tamper_marker(self):
        alice = self.store.create_user('alice', 'secret', 'user')
        bob = self.store.create_user('bob', 'secret', 'user')
        workspace = self.users_dir / alice['id']
        workspace.mkdir(parents=True, exist_ok=True)
        counts = self.store.import_demo(alice['id'], self.bundle(), workspace)
        self.assertEqual(counts['sessions'], 1)
        self.assertEqual(len(self.store.sessions(alice['id'])), 1)
        self.assertEqual(self.store.sessions(bob['id']), [])
        session_id = self.store.sessions(alice['id'])[0]['id']
        job_id = self.store.db.execute(
            'SELECT id FROM jobs WHERE session_id=? ORDER BY id DESC LIMIT 1', (session_id,)).fetchone()[0]
        self.assertFalse(self.store.verify_events(job_id, alice['id'])['ok'])

    def test_database_import_uploads_workspace_and_bundle(self):
        alice = self.store.create_user('alice', 'secret', 'user')
        cookie = self.login('alice', 'secret')
        bundle = self.bundle()
        bundle['workspace'] = {'notes/hello.txt': 'hello'}
        status, counts, _ = self.request('POST', '/api/database/import', {'bundle': bundle}, cookie)
        self.assertEqual(status, 200, counts)
        self.assertEqual(counts['sessions'], 1)
        status, data, _ = self.request('GET', '/api/state', cookie=cookie)
        self.assertEqual(status, 200)
        self.assertEqual(len(data['sessions']), 1)
        self.assertTrue((self.users_dir / alice['id'] / 'notes/hello.txt').is_file())
        bad = self.bundle()
        bad['workspace'] = {'../escape.txt': 'no'}
        status, error, _ = self.request('POST', '/api/database/import', {'bundle': bad}, cookie)
        self.assertEqual(status, 400)
        self.assertIn('Invalid workspace path', error['error'])
        status, error, _ = self.request('POST', '/api/database/import', {}, cookie)
        self.assertEqual(status, 400)
        self.assertIn('Database bundle is required', error['error'])

    def test_delete_all_sessions_is_per_user(self):
        alice = self.store.create_user('alice', 'secret', 'user')
        bob = self.store.create_user('bob', 'secret', 'user')
        alice_profile = self.store.profiles(alice['id'])[0]['id']
        bob_profile = self.store.profiles(bob['id'])[0]['id']
        self.store.create_session('chat', alice_profile, 'Alice 1', user_id=alice['id'])
        self.store.create_session('chat', alice_profile, 'Alice 2', user_id=alice['id'])
        self.store.create_session('chat', bob_profile, 'Bob 1', user_id=bob['id'])
        cookie = self.login('alice', 'secret')
        status, result, _ = self.request('DELETE', '/api/sessions', cookie=cookie)
        self.assertEqual(status, 200, result)
        self.assertEqual(result['deleted'], 2)
        self.assertEqual(self.store.sessions(alice['id']), [])
        self.assertEqual(len(self.store.sessions(bob['id'])), 1)

    def test_delete_all_profiles_resets_account_and_is_per_user(self):
        alice = self.store.create_user('alice', 'secret', 'user')
        bob = self.store.create_user('bob', 'secret', 'user')
        bob_profile = self.store.profiles(bob['id'])[0]['id']
        self.store.create_session('chat', bob_profile, 'Bob 1', user_id=bob['id'])
        workspace = self.users_dir / alice['id']
        workspace.mkdir(parents=True, exist_ok=True)
        self.store.import_demo(alice['id'], self.bundle(), workspace)
        self.assertEqual(len(self.store.profiles(alice['id'])), 2)
        cookie = self.login('alice', 'secret')
        status, result, _ = self.request('DELETE', '/api/profiles', cookie=cookie)
        self.assertEqual(status, 200, result)
        self.assertEqual(result['deleted'], 2)
        self.assertEqual(result['sessions'], 1)
        profiles = self.store.profiles(alice['id'])
        self.assertEqual(len(profiles), 1)
        self.assertEqual(profiles[0]['config']['name'], 'File assistant')
        self.assertEqual(self.store.sessions(alice['id']), [])
        self.assertEqual([p['id'] for p in self.store.profiles(bob['id'])], [bob_profile])
        self.assertEqual(len(self.store.sessions(bob['id'])), 1)

    def test_legacy_model_credential_migrates_to_the_admin_account(self):
        path = Path(self.tmp.name) / 'legacy.sqlite3'
        first = Store(path)
        first.db.close()
        db = sqlite3.connect(path)
        db.execute("INSERT INTO settings(key,value) VALUES ('model_connection', ?)",
                   (json.dumps({'name': 'Old', 'endpoint': 'http://model:8080/v1',
                                'model': 'local-agent', 'credential_id': 'oldcred'}),))
        db.execute("INSERT INTO model_credentials(id,api_key,user_id) VALUES ('oldcred','legacy-secret','')")
        db.commit()
        db.close()
        store = Store(path)
        self.addCleanup(store.db.close)
        connection = store.model_connection()
        self.assertEqual(connection['credential_id'], 'oldcred')
        self.assertEqual(store.model_api_key(connection), 'legacy-secret')

class ToolHardeningTest(unittest.TestCase):
    def test_run_script_timeout_is_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'slow.sh').write_text('sleep 30\n')
            tools = Tools(root)
            old = agent.SCRIPT_TIMEOUT
            agent.SCRIPT_TIMEOUT = 0.5
            try:
                started = time.monotonic()
                with self.assertRaisesRegex(ValueError, 'timeout'):
                    tools._do_run_script(
                        {'scope': '.'}, {'path': 'slow.sh', 'arguments': ''}, root / 'slow.sh')
                self.assertLess(time.monotonic() - started, 5)
            finally:
                agent.SCRIPT_TIMEOUT = old

    def test_mcp_discovery_failure_does_not_break_tool_schemas(self):
        class BrokenMcp:
            def tools_for_model(self):
                raise ValueError('server down')

        with tempfile.TemporaryDirectory() as tmp:
            tools = Tools(Path(tmp), [dict(name='mcp', handler='mcp_call', description='mcp',
                                           scope='.', enabled=True)], mcp=BrokenMcp())
            self.assertIn('unavailable', tools.schemas[0]['function']['description'])

    def test_model_endpoint_allowlist(self):
        connection = {'endpoint': 'http://evil.example/v1'}
        self.assertFalse(endpoint_allowed(connection, {'model'}))
        self.assertFalse(endpoint_allowed(connection, {'*'}))
        self.assertTrue(endpoint_allowed({'endpoint': 'http://sub.example/v1'}, {'*.example'}))


if __name__ == '__main__':
    unittest.main()
