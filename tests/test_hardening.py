import gzip
import http.client
import io
import json
import subprocess
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from harness import model_proxy, resolver
from harness import server as server_module
from harness.agent import CATALOG, Tools, http_request_parts
from harness.engine import Worker
from harness.httpcommon import BoundedThreadingHTTPServer, host_allowed
from harness.model_connection import inspect_connection, validate_connection
from harness.store import Store


def definition(handler, name=None):
    return dict(name=name or handler, handler=handler, description=handler, scope='.', enabled=True)


class CurlTest(unittest.TestCase):
    def run_curl(self, **arguments):
        calls = []

        def fake_run(command, **kwargs):
            calls.append((command, kwargs))
            return type('Completed', (), {'stdout': b'HTTP/1.1 200 OK\r\n\r\nok', 'returncode': 0})()

        with tempfile.TemporaryDirectory() as tmp, \
                patch('harness.agent.global_addresses', return_value=['93.184.216.34']), \
                patch('harness.agent.subprocess.run', fake_run):
            Tools(Path(tmp), [definition('curl')]).execute(
                'curl', {'url': 'http://example.test/', 'method': 'POST', 'body': '', **arguments})
        return calls[0]

    def test_body_is_sent_over_stdin_so_at_sign_never_reads_a_local_file(self):
        command, kwargs = self.run_curl(body='@/etc/passwd')
        self.assertNotIn('@/etc/passwd', command)
        self.assertEqual(command[command.index('--data-binary') + 1], '@-')
        self.assertEqual(kwargs['input'], b'@/etc/passwd')

    def test_globbing_is_disabled_and_empty_body_has_no_data_option(self):
        command, kwargs = self.run_curl(url='http://example.test/[1-5]')
        self.assertIn('--globoff', command)
        self.assertNotIn('--data-binary', command)
        self.assertEqual(kwargs['input'], b'')

    def test_head_uses_head_option_instead_of_request_head(self):
        command, _ = self.run_curl(method='HEAD')
        self.assertIn('--head', command)
        self.assertNotIn('--request', command)


class PrivateNetworkTest(unittest.TestCase):
    def test_non_global_dns_answer_always_fails_the_tool_call(self):
        with tempfile.TemporaryDirectory() as tmp, \
                patch('harness.resolver.public_addresses', return_value=['10.0.0.5']):
            tools = Tools(Path(tmp), [definition('curl'), definition('http_request')])
            arguments = {'url': 'http://internal.test/', 'method': 'GET', 'body': ''}
            with self.assertRaisesRegex(ValueError, 'non-global'):
                tools.execute('curl', arguments)
            with self.assertRaisesRegex(OSError, 'non-global'):
                tools.execute('http_request', arguments)


class ThreadExhaustionTest(unittest.TestCase):
    def test_failed_thread_start_returns_503_and_does_not_leak_the_slot(self):
        class Quiet(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(204)
                self.end_headers()

            def log_message(self, *_args):
                pass

        server = BoundedThreadingHTTPServer(('127.0.0.1', 0), Quiet)
        self.addCleanup(server.server_close)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        real_start = threading.Thread.start
        failures = []

        def start(thread):
            if thread.name.startswith('Thread-') and not failures and getattr(thread, '_target', None) is not None \
                    and 'process_request_thread' in repr(thread._target):
                failures.append(thread)
                raise RuntimeError("can't start new thread")
            return real_start(thread)

        with patch.object(threading.Thread, 'start', start):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            connection.request('GET', '/')
            self.assertEqual(connection.getresponse().status, 503)
        self.assertEqual(len(failures), 1)
        for _ in range(BoundedThreadingHTTPServer.max_requests):
            self.assertTrue(server.request_slots.acquire(blocking=False))

    def test_pid_limit_leaves_headroom_above_the_request_cap(self):
        compose = (Path(__file__).resolve().parents[1] / 'docker-compose.yml').read_text()
        web = compose.split('  model:', 1)[0]
        pids = int(web.split('pids_limit:', 1)[1].split()[0])
        self.assertGreaterEqual(pids, BoundedThreadingHTTPServer.max_requests + 32)


class SessionPaginationTest(unittest.TestCase):
    def test_global_pages_include_jobs_from_every_chat(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            profile_id = store.profiles()[0]['id']
            first = store.create_session('agent', profile_id)
            second = store.create_session('agent', profile_id)
            ids = []
            for session, prompt in [(first, 'first'), (second, 'second'), (first, 'third')]:
                job = store.submit(session['id'], prompt)
                store.event(job['id'], 'tool_start', {'handler': 'curl'})
                store.event(job['id'], 'tool_metrics', {'handler': 'curl', 'seconds': 0.1})
                store.cancel(job['id'])
                ids.append(job['id'])

            jobs, more = store.jobs_page(2)
            self.assertEqual([job['id'] for job in jobs], ids[1:])
            self.assertEqual({job['session_id'] for job in jobs}, {first['id'], second['id']})
            self.assertTrue(more)
            older, more = store.jobs_page(2, before=jobs[0]['id'])
            self.assertEqual([job['id'] for job in older], ids[:1])
            self.assertFalse(more)
            self.assertTrue(all(job['events'] for job in jobs + older))
            summary = store.log_summary()
            self.assertEqual(summary['jobs'], 3)
            self.assertEqual(summary['tool_calls'], 3)

    def test_pages_are_newest_first_windowed_and_carry_their_own_events_and_approvals(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            session = store.create_session('agent', store.profiles()[0]['id'])
            ids = []
            for index in range(5):
                job = store.submit(session['id'], f'prompt {index}')
                store.event(job['id'], 'tool_start', {'handler': 'curl'})
                store.cancel(job['id'])
                ids.append(job['id'])
            jobs, more = store.session_page(session['id'], 2)
            self.assertEqual([job['id'] for job in jobs], ids[3:])
            self.assertTrue(more)
            self.assertTrue(all(any(e['kind'] == 'tool_start' for e in job['events']) for job in jobs))
            self.assertTrue(all(job['approvals'] == [] for job in jobs))
            older, more = store.session_page(session['id'], 2, before=jobs[0]['id'])
            self.assertEqual([job['id'] for job in older], ids[1:3])
            self.assertTrue(more)
            oldest, more = store.session_page(session['id'], 2, before=older[0]['id'])
            self.assertEqual([job['id'] for job in oldest], ids[:1])
            self.assertFalse(more)
            self.assertEqual([job['id'] for job in store.session_page(session['id'])[0]], ids)
            self.assertEqual(store.session_page('missing', 2), ([], False))

    def test_api_clamps_limit_and_reports_has_more(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            session = store.create_session('agent', store.profiles()[0]['id'])
            for index in range(3):
                store.cancel(store.submit(session['id'], f'p{index}')['id'])
            server = ThreadingHTTPServer(('127.0.0.1', 0), server_module.Handler)
            server.store = store
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)

            def get(query):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                connection.request('GET', f'/api/sessions/{session["id"]}{query}')
                response = connection.getresponse()
                return response.status, json.loads(response.read())

            status, page = get('?limit=2')
            self.assertEqual((status, len(page['jobs']), page['has_more']), (200, 2, True))
            status, page = get(f'?limit=2&before={page["jobs"][0]["id"]}')
            self.assertEqual((status, len(page['jobs']), page['has_more']), (200, 1, False))
            self.assertEqual(len(get('?limit=0')[1]['jobs']), 1)
            self.assertEqual(len(get('')[1]['jobs']), 3)
            self.assertEqual(get('?limit=abc')[0], 400)

            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            connection.request('GET', '/api/jobs?limit=2')
            response = connection.getresponse()
            global_page = json.loads(response.read())
            self.assertEqual((response.status, len(global_page['jobs']), global_page['has_more']), (200, 2, True))
            self.assertEqual(global_page['summary']['jobs'], 3)


class ModelConnectionTest(unittest.TestCase):
    FIRST = {'name': 'Bundled model', 'endpoint': 'http://model:8080/v1', 'model': 'local-agent'}
    SECOND = {'name': 'Remote Qwen', 'endpoint': 'http://192.0.2.10:11434/v1', 'model': 'qwen3.5'}

    def test_validation_normalizes_base_url_and_rejects_credentials_or_completion_path(self):
        value = validate_connection({'name': ' Test ', 'endpoint': 'http://model:8080/v1/', 'model': ' qwen '})
        self.assertEqual(value, {'name': 'Test', 'endpoint': 'http://model:8080/v1', 'model': 'qwen'})
        for endpoint in ['model:8080/v1', 'http://user:pass@model/v1',
                         'http://model/v1/chat/completions', 'file:///tmp/model']:
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                validate_connection({'name': 'x', 'endpoint': endpoint, 'model': 'x'})

    def test_discovery_uses_bearer_auth_without_returning_it(self):
        response = io.BytesIO(b'{"data":[{"id":"qwen3.5"}]}')
        with patch('urllib.request.urlopen', return_value=response) as urlopen:
            result = inspect_connection(self.SECOND, 'test-token')
        self.assertTrue(result['ready'])
        self.assertNotIn('test-token', json.dumps(result))
        self.assertEqual(urlopen.call_args.args[0].headers['Authorization'], 'Bearer test-token')

    def test_store_persists_connection_and_snapshots_it_into_each_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'db'
            store = Store(path, self.FIRST)
            session = store.create_session('agent', store.profiles()[0]['id'])
            first = store.submit(session['id'], 'first')
            store.cancel(first['id'])
            store.save_model_connection(self.SECOND)
            second = store.submit(session['id'], 'second')
            self.assertEqual(first['config']['model_connection'], self.FIRST)
            self.assertEqual(second['config']['model_connection'], self.SECOND)
            store.db.close()
            self.assertEqual(Store(path, self.FIRST).model_connection(), self.SECOND)

    def test_api_key_is_write_only_and_jobs_snapshot_only_a_credential_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db', self.FIRST)
            saved = store.save_model_connection(self.SECOND, api_key='test-secret')
            self.assertNotIn('api_key', saved)
            self.assertEqual(store.model_api_key(saved), 'test-secret')
            session = store.create_session('agent', store.profiles()[0]['id'])
            job = store.submit(session['id'], 'hello')
            snapshot = job['config']['model_connection']
            self.assertNotIn('api_key', snapshot)
            self.assertRegex(snapshot['credential_id'], r'^[0-9a-f]{32}$')
            self.assertNotIn('test-secret', json.dumps(job))

    def test_saved_key_is_not_reused_for_a_different_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db', self.FIRST)
            first = store.save_model_connection(self.FIRST, api_key='first-secret')
            changed = store.save_model_connection(self.SECOND)
            self.assertNotIn('credential_id', changed)
            self.assertIsNone(store.model_api_key(changed))
            self.assertIsNone(store.model_api_key(first))

    def test_replaced_credentials_survive_only_while_an_old_job_is_pending(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db', self.FIRST)
            first = store.save_model_connection(self.FIRST, api_key='first-secret')
            session = store.create_session('agent', store.profiles()[0]['id'])
            job = store.submit(session['id'], 'queued with first key')
            second = store.save_model_connection(self.SECOND, api_key='second-secret')
            self.assertEqual(store.db.execute('SELECT count(*) FROM model_credentials').fetchone()[0], 2)
            self.assertEqual(store.model_api_key(first), 'first-secret')
            store.cancel(job['id'])
            self.assertEqual(store.db.execute('SELECT count(*) FROM model_credentials').fetchone()[0], 1)
            self.assertIsNone(store.model_api_key(first))
            self.assertEqual(store.model_api_key(second), 'second-secret')

    @patch.object(server_module, 'MODEL_HOSTS', {'model', 'localhost', '127.0.0.1', '192.0.2.10'})
    def test_api_returns_tests_and_saves_connection(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db', self.FIRST)
            server = ThreadingHTTPServer(('127.0.0.1', 0), server_module.Handler)
            server.store = store
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)

            def request(method, path, body=None):
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                payload = json.dumps(body).encode() if body is not None else None
                connection.request(method, path, payload, {'Content-Type': 'application/json'})
                response = connection.getresponse()
                return response.status, json.loads(response.read())

            status = {'ready': True, 'latency_ms': 12, 'available_models': ['qwen3.5'], 'error': ''}
            with patch('harness.server.inspect_connection', return_value=status) as inspect:
                code, current = request('GET', '/api/model')
                self.assertEqual((code, current['endpoint'], current['model']), (200, self.FIRST['endpoint'], 'local-agent'))
                self.assertFalse(current['api_key_set'])
                candidate = {**self.SECOND, 'api_key': 'test-secret', 'clear_api_key': False}
                code, tested = request('POST', '/api/model/test', candidate)
                self.assertEqual((code, tested['ready'], tested['endpoint']), (200, True, self.SECOND['endpoint']))
                self.assertNotIn('api_key', tested)
                self.assertEqual(inspect.call_args.args[1], 'test-secret')
                code, saved = request('POST', '/api/model', candidate)
                self.assertTrue(saved['api_key_set'])
                self.assertNotIn('api_key', saved)
                internal = store.model_connection()
                self.assertEqual({key: internal[key] for key in self.SECOND}, self.SECOND)
                self.assertEqual(store.model_api_key(internal), 'test-secret')
                code, kept = request('POST', '/api/model', {**self.SECOND, 'api_key': '', 'clear_api_key': False})
                self.assertTrue(kept['api_key_set'])
                code, cleared = request('POST', '/api/model', {**self.SECOND, 'api_key': '', 'clear_api_key': True})
                self.assertFalse(cleared['api_key_set'])

    @patch.object(server_module, 'MODEL_HOSTS', {'model', 'localhost', '127.0.0.1', '192.0.2.10'})
    def test_model_test_does_not_send_a_saved_key_to_a_changed_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db', self.FIRST)
            store.save_model_connection(self.FIRST, api_key='saved-secret')
            server = ThreadingHTTPServer(('127.0.0.1', 0), server_module.Handler)
            server.store = store
            threading.Thread(target=server.serve_forever, daemon=True).start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            body = json.dumps({**self.SECOND, 'api_key': '', 'clear_api_key': False}).encode()
            with patch('harness.server.inspect_connection', return_value={'ready': False}) as inspect:
                connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                connection.request('POST', '/api/model/test', body, {'Content-Type': 'application/json'})
                response = connection.getresponse()
                self.assertEqual(response.status, 200)
                response.read()
            self.assertIsNone(inspect.call_args.args[1])


class ApiRobustnessTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.store = Store(Path(self.tmp.name) / 'db')
        self.server = ThreadingHTTPServer(('127.0.0.1', 0), server_module.Handler)
        self.server.store = self.store
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def call(self, method, path, body=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        data = json.dumps(body).encode() if body is not None else None
        connection.request(method, path, body=data, headers={'Content-Type': 'application/json'})
        response = connection.getresponse()
        return response.status, response.read(), response

    def test_non_string_ids_are_client_errors_not_dropped_connections(self):
        profile = self.store.profiles()[0]['id']
        for path, body in [('/api/sessions', {'mode': 'chat', 'profile_id': {'a': 1}}),
                           ('/api/sessions', {'mode': 'chat', 'profile_id': [1]}),
                           ('/api/sessions', {'mode': ['chat'], 'profile_id': profile}),
                           ('/api/profiles', {'config': {}, 'id': {'a': 1}}),
                           ('/api/approvals/1', {'decision': {'a': 1}})]:
            with self.subTest(path=path, body=body):
                self.assertEqual(self.call('POST', path, body)[0], 400)

    def test_profile_ids_cannot_escape_the_profile_route(self):
        config = self.store.profiles()[0]['config']
        for profile_id in ['../sessions/victim', 'a/b', '.', '%2e%2e']:
            with self.subTest(profile_id=profile_id), self.assertRaisesRegex(ValueError, 'Profile id'):
                self.store.save_profile(config, profile_id)

    def test_unexpected_exceptions_become_a_generic_500(self):
        with patch.object(Store, 'profiles', side_effect=RuntimeError('boom /secret/path')), \
                patch.object(server_module.Handler, 'log_error'):
            status, body, _ = self.call('GET', '/api/state')
        self.assertEqual(status, 500)
        self.assertNotIn(b'secret', body)

    def test_unsupported_methods_get_a_json_405_with_allow_header(self):
        for method in ['PUT', 'PATCH', 'OPTIONS', 'HEAD']:
            with self.subTest(method=method):
                status, _, response = self.call(method, '/api/state')
                self.assertEqual(status, 405)
                self.assertEqual(response.getheader('Allow'), 'GET, POST, DELETE')


class StaticAssetTest(unittest.TestCase):
    def test_assets_are_gzipped_on_request_and_identical_after_decompression(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), server_module.Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        expected = (Path(server_module.ROOT) / 'web' / 'style.css').read_bytes()

        def fetch(path, encoding):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            connection.request('GET', path, headers={'Accept-Encoding': encoding})
            response = connection.getresponse()
            return response, response.read()

        response, body = fetch('/style.css', 'gzip, deflate')
        self.assertEqual(response.getheader('Content-Encoding'), 'gzip')
        self.assertEqual(response.getheader('Vary'), 'Accept-Encoding')
        self.assertEqual(response.getheader('Content-Security-Policy').split(';')[0], "default-src 'self'")
        self.assertEqual(gzip.decompress(body), expected)
        self.assertLess(len(body), len(expected) // 3)
        response, body = fetch('/style.css', 'identity')
        self.assertIsNone(response.getheader('Content-Encoding'))
        self.assertEqual(body, expected)
        self.assertEqual(fetch('/chat/abc', 'gzip')[0].status, 200)


class UrlParserDifferentialTest(unittest.TestCase):
    def check(self, url):
        with tempfile.TemporaryDirectory() as tmp, \
                patch('harness.agent.global_addresses', return_value=['93.184.216.34']), \
                patch('harness.agent.subprocess.run') as run:
            tools = Tools(Path(tmp), [definition('curl'), definition('http_request')])
            for tool in ['curl', 'http_request']:
                with self.assertRaises(ValueError, msg=f'{tool} accepted {url!r}'):
                    tools.execute(tool, {'url': url, 'method': 'GET', 'body': ''})
            run.assert_not_called()

    def test_urls_that_curl_and_urllib_could_parse_differently_are_rejected(self):
        for url in ['http://allowed.test\\@evil.test/', 'http://allowed.test@evil.test/',
                    'http://ex%61mple.test/', 'http://example.test/a b', 'http://example.test/\x00',
                    'http://exämple.test/', 'ftp://example.test/', 'http:///path', 'http://example.test:99999/']:
            with self.subTest(url=url):
                self.check(url)

    def test_http_request_still_accepts_plain_urls(self):
        parsed, method, body = http_request_parts(
            {'url': 'https://api.example.test:8443/v1?q=1', 'method': 'post', 'body': 'x'})
        self.assertEqual((parsed.hostname, parsed.port, method, body), ('api.example.test', 8443, 'POST', b'x'))


class TreeTest(unittest.TestCase):
    def test_tree_respects_depth_symlinks_and_entry_cap_without_a_full_walk(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'a' / 'b' / 'c').mkdir(parents=True)
            (root / 'a' / 'b' / 'c' / 'deep.txt').write_text('x')
            (root / 'link').symlink_to(root / 'a')
            tools = Tools(root, [definition('tree')])
            shallow = tools.execute('tree', {'path': '.', 'max_depth': '2'})
            self.assertEqual(shallow.splitlines(), ['.', '  a/', '    b/'])
            self.assertIn('deep.txt', tools.execute('tree', {'path': '.', 'max_depth': '4'}))
            for index in range(450):
                (root / f'f{index:03}').write_text('')
            capped = tools.execute('tree', {'path': '.', 'max_depth': '1'}).splitlines()
            self.assertEqual(len(capped), 401)
            self.assertTrue(capped[-1].startswith('… truncated'))


class BoundedServerTest(unittest.TestCase):
    def test_overflow_gets_a_503_and_frees_the_slot_afterwards(self):
        class Quiet(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(204)
                self.end_headers()

            def log_message(self, *_args):
                pass

        class Tiny(BoundedThreadingHTTPServer):
            max_requests = 1

        server = Tiny(('127.0.0.1', 0), Quiet)
        self.addCleanup(server.server_close)
        self.assertTrue(server.request_slots.acquire(blocking=False))
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        for _ in range(100):
            connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
            connection.request('GET', '/', headers={'X-Padding': 'x' * 4000})
            self.assertEqual(connection.getresponse().status, 503)
            connection.close()
        server.request_slots.release()
        connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        connection.request('GET', '/')
        self.assertEqual(connection.getresponse().status, 204)


class ProfileLimitTest(unittest.TestCase):
    def test_profiles_are_not_capped(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            config = store.profiles()[0]['config']
            for _ in range(40):
                store.save_profile(config)
            self.assertEqual(len(store.profiles()), 41)

    def test_old_profiles_gain_new_module_fields_on_open(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'db'
            store = Store(path)
            profile = store.profiles()[0]
            del profile['config']['modules']['firewall']['filter_user_input']
            profile['config']['modules']['firewall']['block_private_networks'] = True
            del profile['config']['modules']['input_gate']
            store.db.execute('UPDATE profiles SET config=? WHERE id=?',
                             (json.dumps(profile['config']), profile['id']))
            store.db.commit()
            store.db.close()
            migrated = Store(path).profiles()[0]['config']['modules']
            self.assertIn('input_gate', migrated)
            self.assertFalse(migrated['firewall']['filter_user_input'])
            self.assertNotIn('block_private_networks', migrated['firewall'])


class DispatchTest(unittest.TestCase):
    def test_every_catalog_operation_has_an_implementation(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = Tools(Path(tmp), [])
            for handler in CATALOG:
                self.assertTrue(callable(getattr(tools, f'_do_{handler}', None)), handler)


class ApprovalRuleTest(unittest.TestCase):
    def test_escaping_script_path_yields_a_rule_without_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            tools = Tools(Path(tmp), [definition('run_script')])
            rule = tools.approval_rule('run_script', {'path': '../../etc/passwd', 'arguments': ''})
        self.assertNotIn('fingerprint', rule)


class FakeModelWorkerTest(unittest.TestCase):
    """Drives Worker.process with a scripted model; no llama.cpp is needed."""

    def run_job(self, replies, tools, setup=None):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'workspace').mkdir()
            if setup:
                setup(root / 'workspace')
            store = Store(root / 'db')
            profile = store.profiles()[0]
            profile['config']['tools'] = tools
            store.save_profile(profile['config'], profile['id'])
            session = store.create_session('agent', profile['id'])
            store.submit(session['id'], 'do it')
            job = store.claim()
            answers = iter(replies)
            with patch('harness.engine.complete', lambda *a, **k: next(answers)), \
                    patch('harness.engine.token_count', lambda *a, **k: 10):
                Worker(store, root / 'workspace', 'http://unused/v1').process(job)
            kinds = [event['kind'] for event in store.events(job['id'])]
            results = [event['data']['result'] for event in store.events(job['id'])
                       if event['kind'] == 'tool_result']
            return store.job(job['id'])['status'], kinds, results

    @staticmethod
    def call(name, arguments, call_id='c1'):
        return {'role': 'assistant', 'content': '', 'tool_calls': [{
            'id': call_id, 'type': 'function', 'function': {'name': name, 'arguments': arguments}}]}

    def test_non_object_tool_arguments_become_a_tool_error_not_a_failed_job(self):
        status, _, results = self.run_job(
            [self.call('read_file', '["x"]'), {'role': 'assistant', 'content': 'done'}],
            [definition('read_file')])
        self.assertEqual(status, 'complete')
        self.assertIn('Invalid tool arguments', results[0])

    def test_hostile_http_failures_become_tool_errors_not_a_failed_job(self):
        for error in [http.client.IncompleteRead(b'x'), http.client.BadStatusLine('x'),
                      subprocess.TimeoutExpired('curl', 20)]:
            with self.subTest(error=type(error).__name__), \
                    patch('harness.agent.Tools.execute', side_effect=error):
                arguments = json.dumps({'path': 'a.txt'})
                status, _, results = self.run_job(
                    [self.call('read_file', arguments), {'role': 'assistant', 'content': 'done'}],
                    [definition('read_file')])
                self.assertEqual(status, 'complete')
                self.assertTrue(results[0].startswith('ERROR:'))

    def test_escaping_run_script_path_does_not_crash_the_job(self):
        status, kinds, _ = self.run_job(
            [self.call('run_script', json.dumps({'path': '../x.sh', 'arguments': ''}))],
            [definition('run_script')])
        self.assertEqual(status, 'waiting_approval')
        self.assertNotIn('error', kinds)

    def test_oversized_script_is_a_tool_error_not_a_failed_job(self):
        status, _, results = self.run_job(
            [self.call('run_script', json.dumps({'path': 'huge.sh', 'arguments': ''})),
             {'role': 'assistant', 'content': 'done'}],
            [definition('run_script')],
            lambda workspace: (workspace / 'huge.sh').write_bytes(b'x' * (1024 * 1024 + 1)))
        self.assertEqual(status, 'complete')
        self.assertIn('limited to 1 MiB', results[0])


class ToolCountTest(unittest.TestCase):
    def test_counts_are_grouped_by_handler_and_scoped_to_the_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            session = store.create_session('agent', store.profiles()[0]['id'])
            first = store.submit(session['id'], 'one')
            for handler in ['curl', 'curl', 'run_script']:
                store.event(first['id'], 'tool_start', dict(handler=handler))
            store.event(first['id'], 'tool_result', dict(handler='curl'))
            self.assertEqual(store.tool_start_counts(first['id']), {'curl': 2, 'run_script': 1})
            self.assertEqual(store.tool_start_counts(first['id'] + 1), {})


class ResolverCacheTest(unittest.TestCase):
    def setUp(self):
        resolver._cache.clear()

    def test_repeated_lookups_within_ttl_resolve_once(self):
        with patch('harness.resolver._resolve', return_value=['93.184.216.34']) as resolve:
            self.assertEqual(resolver.public_addresses('Example.test'), ['93.184.216.34'])
            self.assertEqual(resolver.public_addresses('example.test.'), ['93.184.216.34'])
        self.assertEqual(resolve.call_count, 1)

    def test_expired_entries_and_ip_literals(self):
        with patch('harness.resolver._resolve', return_value=['93.184.216.34']) as resolve:
            resolver.public_addresses('example.test')
            with patch('harness.resolver.time.monotonic', return_value=1e9):
                resolver.public_addresses('example.test')
            self.assertEqual(resolver.public_addresses('127.0.0.1'), ['127.0.0.1'])
        self.assertEqual(resolve.call_count, 2)

    def test_multicast_is_global_for_python_but_still_rejected(self):
        with patch('harness.resolver._resolve', return_value=['224.0.0.1']), \
                self.assertRaisesRegex(ValueError, 'non-global'):
            resolver.global_addresses('multicast.test')

    def test_cache_cannot_hide_a_non_global_answer(self):
        with patch('harness.resolver._resolve', return_value=['100.64.0.1']):
            for _ in range(2):
                with self.assertRaisesRegex(ValueError, 'non-global'):
                    resolver.global_addresses('rebind.test')


class ModelProxyTest(unittest.TestCase):
    def setUp(self):
        class Upstream(BaseHTTPRequestHandler):
            def do_POST(self):
                body = self.rfile.read(int(self.headers['Content-Length']))
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'echo:' + body)

            def log_message(self, *_args):
                pass

        self.upstream = ThreadingHTTPServer(('127.0.0.1', 0), Upstream)
        self.proxy = model_proxy.Server(('127.0.0.1', 0), model_proxy.Handler)
        self.threads = [threading.Thread(target=s.serve_forever, daemon=True)
                        for s in (self.upstream, self.proxy)]
        for thread in self.threads:
            thread.start()
        patches = [patch.object(model_proxy, 'UPSTREAM_HOST', '127.0.0.1'),
                   patch.object(model_proxy, 'UPSTREAM_PORT', self.upstream.server_port),
                   patch.object(model_proxy, 'ALLOWED_HOSTS', {'localhost', '127.0.0.1'})]
        for item in patches:
            item.start()
            self.addCleanup(item.stop)

    def tearDown(self):
        for server in (self.proxy, self.upstream):
            server.shutdown()
            server.server_close()

    def post(self, host):
        connection = http.client.HTTPConnection('127.0.0.1', self.proxy.server_port, timeout=5)
        connection.request('POST', '/v1/x', body=b'hi', headers={'Host': host})
        response = connection.getresponse()
        return response.status, response.read()

    def test_allowed_host_is_proxied(self):
        self.assertEqual(self.post('localhost:18080'), (200, b'echo:hi'))

    def test_rebinding_host_is_rejected_before_reaching_the_model(self):
        self.assertEqual(self.post('evil.example:18080')[0], 421)

    def test_unreachable_upstream_returns_502(self):
        with patch.object(model_proxy, 'UPSTREAM_PORT', 1):
            self.assertEqual(self.post('localhost:18080')[0], 502)

    def test_host_allowed_accepts_wildcard_and_rejects_malformed_hosts(self):
        self.assertTrue(host_allowed('anything:1', {'*'}))
        self.assertFalse(host_allowed(None, {'*'}))
        self.assertFalse(host_allowed('[bad', {'*'}))
        self.assertTrue(host_allowed('LocalHost.:1', {'localhost'}))


if __name__ == '__main__':
    unittest.main()
