import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from harness.engine import Worker, fit_context
from harness.agent import Tools
from harness.store import Store
from harness.modules.approvals import ApprovalModule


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
                with patch('harness.agent.global_addresses', return_value=['127.0.0.1']):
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

    def test_chat_chrome_uses_compact_vertical_spacing(self):
        style = (Path(__file__).resolve().parents[1] / 'app' / 'harness' / 'web' / 'style.css').read_text(encoding='utf-8')
        self.assertIn('height:6dvh', style)
        self.assertIn('padding:1.4dvh 34px .8dvh', style)
        self.assertIn('padding:0 34px 1dvh', style)
        self.assertIn('padding:1.5dvh max(2.5vw,16%)', style)
        self.assertIn('min-height:5dvh', style)

    def test_internals_tab_has_localized_static_pipeline(self):
        web = Path(__file__).resolve().parents[1] / 'app' / 'harness' / 'web'
        html = (web / 'index.html').read_text(encoding='utf-8')
        script = (web / 'app.js').read_text(encoding='utf-8')
        style = (web / 'style.css').read_text(encoding='utf-8')
        self.assertIn('id="internals-tab"', html)
        self.assertIn('id="internals-view"', html)
        self.assertIn('id="internals-actors"', html)
        self.assertIn('id="internals-pipeline"', html)
        self.assertNotIn('id="internals-instruction"', html)
        self.assertIn('const internalsSteps =', script)
        self.assertIn('<tool_call>', script)
        self.assertIn("actor:{en:'MODEL API'", script)
        self.assertIn('.internals-actors', style)
        self.assertIn('function selectInternals', script)
        self.assertIn('<strong>${h(step.title[language])}</strong></button>', script)
        self.assertNotIn('<strong>${h(step.title[language])}</strong><pre>${h(step.payload[language])}</pre>', script)
        self.assertNotIn("inspect:'", script)
        self.assertIn('step.input[language]', script)
        self.assertIn('step.output[language]', script)
        self.assertIn('step.inputData', script)
        self.assertIn('step.outputData', script)
        self.assertIn("example:'EXAMPLE OF ACTUAL DATA'", script)
        self.assertIn("example:'ПРИМЕР РЕАЛЬНЫХ ДАННЫХ'", script)
        self.assertIn('.internals-io-grid', style)
        self.assertNotIn('function advanceInternals', script)
        self.assertNotIn('internalsSending', script)
        self.assertNotIn('internalsTimer', script)
        self.assertNotIn('id="internals-reset"', html)
        self.assertIn("setTab('internals')", script)
        self.assertIn('approval_requested', script)
        self.assertIn('policy_denied', script)
        self.assertIn('model_metrics', script)
        self.assertIn('global_addresses', script)
        self.assertIn('ModulePipeline', script)
        self.assertIn('SQLITE / LOGS', script)
        self.assertIn('sanitize_messages', script)
        self.assertIn('sanitize_response', script)
        self.assertIn('always_allow_actions', script)
        self.assertIn('verify_chain', script)
        self.assertIn('.internals-system-map', style)
        self.assertIn('.internals-stage', style)
        self.assertNotIn('.internals-packet', style)
        self.assertNotIn('@keyframes internals-send', style)
        self.assertNotIn('.internals-instruction', style)

    def test_browser_routes_have_server_side_spa_fallback(self):
        root = Path(__file__).resolve().parents[1]
        script = (root / 'app' / 'harness' / 'web' / 'app.js').read_text(encoding='utf-8')
        server = (root / 'app' / 'harness' / 'server.py').read_text(encoding='utf-8')
        self.assertIn('function applyRoute()', script)
        self.assertIn('history.pushState', script)
        self.assertIn("`/chat/${encodeURIComponent(session.id)}`", script)
        self.assertIn("`/workshop/${encodeURIComponent(draftId)}`", script)
        self.assertIn("navigate('/internals')", script)
        self.assertIn("parts[0] in {'chat', 'workshop', 'internals', 'logs', 'users'}", server)

    def test_logs_tab_has_per_chat_metrics_and_raw_events(self):
        web = Path(__file__).resolve().parents[1] / 'app' / 'harness' / 'web'
        html = (web / 'index.html').read_text(encoding='utf-8')
        script = (web / 'app.js').read_text(encoding='utf-8')
        style = (web / 'style.css').read_text(encoding='utf-8')
        self.assertIn('id="logs-tab"', html)
        self.assertIn('id="logs-view"', html)
        self.assertIn('id="logs-summary"', html)
        self.assertIn('id="logs-events"', html)
        self.assertIn('id="logs-scope-toggle"', html)
        self.assertIn('id="logs-load-earlier"', html)
        self.assertIn('#logs-load-earlier{', style)
        self.assertIn('calc((100% - 1220px)/2)', style)
        self.assertIn('function renderLogs()', script)
        self.assertIn('async function loadAllLogs(', script)
        self.assertIn("'jobs?limit=20'", script)
        self.assertIn('allLogSummary', script)
        self.assertIn('visibleJobs.slice().reverse().map(job =>', script)
        self.assertIn("job.events.filter(event => event.kind !== 'delta').slice().reverse().map(event =>", script)
        self.assertIn('<details class="log-job"', script)
        self.assertIn('<summary class="log-job-summary">', script)
        self.assertIn('model_metrics', script)
        self.assertIn('tool_metrics', script)
        self.assertIn('function renderForensicEvidence(', script)
        self.assertIn('data-audit-evidence=', script)
        self.assertIn('chat-forensics', script)
        self.assertIn('function displayedToolResult(', script)
        self.assertIn('computed_hash', script)
        self.assertIn('stored_hash', script)
        self.assertIn('.log-forensics', style)
        self.assertIn('.hash-comparison', style)
        self.assertIn("`/logs/${encodeURIComponent(session.id)}`", script)
        self.assertIn('.logs-summary', style)

    def test_sidebar_exposes_model_connection_and_editor(self):
        web = Path(__file__).resolve().parents[1] / 'app' / 'harness' / 'web'
        html = (web / 'index.html').read_text(encoding='utf-8')
        script = (web / 'app.js').read_text(encoding='utf-8')
        style = (web / 'style.css').read_text(encoding='utf-8')
        for identifier in ['model-endpoint', 'model-id', 'model-settings-open', 'model-dialog',
                           'model-connection-form', 'model-api-key', 'model-clear-api-key',
                           'model-test', 'model-save']:
            self.assertIn(f'id="{identifier}"', html)
        self.assertIn('type="password"', html)
        self.assertIn('<details class="model-details-panel"', html)
        self.assertNotIn('<details class="model-details-panel" open', html)
        self.assertIn('<summary class="model-summary">', html)
        self.assertIn('id="sidebar-toggle"', html)
        self.assertIn("localStorage.getItem('harness-sidebar-collapsed')", script)
        self.assertIn("document.body.classList.toggle('sidebar-collapsed'", script)
        self.assertIn('.sidebar-collapsed .sidebar', style)
        self.assertIn("api('model/test'", script)
        self.assertIn("api('model'", script)
        self.assertIn('api_key_set', script)
        self.assertIn('.model-endpoint', style)
        self.assertIn('.model-details-panel[open]', style)
        self.assertIn('flex:0 0 34px', style)

    def test_approval_and_firewall_controls_are_exposed_in_workshop(self):
        web = Path(__file__).resolve().parents[1] / 'app' / 'harness' / 'web'
        html = (web / 'index.html').read_text(encoding='utf-8')
        script = (web / 'app.js').read_text(encoding='utf-8')
        self.assertIn('data-module-name="approvals"', html)
        self.assertIn('id="http-allowlist"', html)
        self.assertNotIn('block_private_networks', html)
        self.assertIn('data-approval=', script)
        self.assertIn("api('approvals/'", script)
        self.assertIn("await selectSession(session.id, false, 'chat')", script)
        self.assertIn('data-decision="always_allow_domain"', script)
        self.assertIn('data-decision="always_allow_action"', script)
        self.assertIn('always_allow_actions', script)
        self.assertIn('approval.details', script)
        self.assertIn("['http_request', 'curl'].includes(approval.handler)", script)
        self.assertIn('id="approval-rules"', html)
        self.assertNotIn('data-module-key="always_allow_http_domains"', html)
        self.assertIn('function renderApprovalRules()', script)
        self.assertIn('data-remove-approval-domain', script)
        self.assertIn("api('profiles/' + encodeURIComponent(draftId)", script)
        self.assertIn("replace('{name}', () => draft.name)", script)
        self.assertEqual(script.count('function clearSelectedSession()'), 1)
        self.assertEqual(script.count('clearSelectedSession();'), 4)
        self.assertEqual(script.count("localStorage.removeItem('harness-session')"), 1)
        for identifier in ['context-bar', 'model-details-panel', 'max-steps', 'max-tokens', 'context-tokens']:
            self.assertNotIn(f'id="{identifier}"', html)


class StoreTest(unittest.TestCase):
    def test_http_domain_can_be_approved_for_current_and_future_jobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Store(root / 'db')
            profile = store.profiles()[0]
            session = store.create_session('agent', profile['id'])
            job = store.submit(session['id'], 'fetch weather')
            store.claim()
            store.pause_for_approval(job['id'], {
                'messages': [], 'step': 1, 'response': {}, 'call_index': 0,
                'results': [], 'seconds': 0,
            }, {
                'call_id': 'call-http', 'step': 1, 'name': 'http_request',
                'handler': 'http_request', 'arguments': {
                    'url': 'https://api.open-meteo.com/v1/forecast',
                    'method': 'GET', 'body': ''},
                'reason': 'External request',
            })
            approval = store.approvals(job['id'])[0]
            resolved = store.resolve_approval(approval['id'], 'always_allow_domain')

            saved = store.profiles()[0]['config']['modules']['approvals']
            snapshot = store.job(job['id'])['config']['modules']['approvals']
            self.assertEqual(saved['always_allow_http_domains'], ['api.open-meteo.com'])
            self.assertEqual(snapshot['always_allow_http_domains'], ['api.open-meteo.com'])
            event = next(item for item in store.events(job['id'])
                         if item['kind'] == 'approval_resolved')
            self.assertEqual(event['data']['scope'], 'domain')
            self.assertEqual(event['data']['domain'], 'api.open-meteo.com')
            self.assertEqual(resolved['domain'], 'api.open-meteo.com')
            decision = ApprovalModule(store, store.job(job['id']), snapshot).before_tool({
                'writes': True, 'handler': 'http_request', 'call': {'id': 'future-call'},
                'arguments': {'url': 'https://api.open-meteo.com/other'},
            })
            self.assertEqual(decision['action'], 'allow')
            self.assertEqual(decision['approval_domain'], 'api.open-meteo.com')
            store.db.close()

    def test_exact_side_effect_can_be_approved_for_future_jobs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Store(root / 'db')
            profile = store.profiles()[0]
            session = store.create_session('agent', profile['id'])
            job = store.submit(session['id'], 'run checked script')
            store.claim()
            rule = {
                'handler': 'run_script',
                'arguments': {'path': 'checked.sh', 'arguments': '--dry-run'},
                'fingerprint': {'sha256': 'a' * 64},
            }
            store.pause_for_approval(job['id'], {
                'messages': [], 'step': 1, 'response': {}, 'call_index': 0,
                'results': [], 'seconds': 0,
            }, {
                'call_id': 'call-script', 'step': 1, 'name': 'run_checked',
                'handler': 'run_script', 'arguments': rule['arguments'],
                'rule': rule, 'details': {'sha256': 'a' * 64, 'content': '#!/bin/sh\necho ok\n'},
                'reason': 'Side effect',
            })
            approval = store.approvals(job['id'])[0]
            resolved = store.resolve_approval(approval['id'], 'always_allow_action')

            saved = store.profiles()[0]['config']['modules']['approvals']
            self.assertEqual(saved['always_allow_actions'], [rule])
            self.assertEqual(resolved['scope'], 'action')
            decision = ApprovalModule(store, store.job(job['id']), saved).before_tool({
                'writes': True, 'handler': 'run_script', 'call': {'id': 'future-call'},
                'arguments': rule['arguments'], 'approval_rule': rule,
            })
            self.assertEqual(decision['action'], 'allow')
            self.assertEqual(decision['approval_scope'], 'action')
            store.db.close()

    def test_curl_domain_can_be_approved_permanently(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            profile = store.profiles()[0]
            session = store.create_session('agent', profile['id'])
            job = store.submit(session['id'], 'curl example')
            store.claim()
            arguments = {'url': 'https://api.example.com/v1', 'method': 'GET', 'body': ''}
            store.pause_for_approval(job['id'], {
                'messages': [], 'step': 1, 'response': {}, 'call_index': 0,
                'results': [], 'seconds': 0,
            }, {
                'call_id': 'call-curl', 'step': 1, 'name': 'curl', 'handler': 'curl',
                'arguments': arguments, 'rule': {'handler': 'curl', 'arguments': arguments},
                'details': {}, 'reason': 'External request',
            })
            approval = store.approvals(job['id'])[0]
            store.resolve_approval(approval['id'], 'always_allow_domain')
            config = store.profiles()[0]['config']['modules']['approvals']
            decision = ApprovalModule(store, store.job(job['id']), config).before_tool({
                'writes': True, 'handler': 'curl', 'call': {'id': 'future-curl'},
                'arguments': arguments,
                'approval_rule': {'handler': 'curl', 'arguments': arguments},
            })
            self.assertEqual(decision['action'], 'allow')
            self.assertEqual(decision['approval_domain'], 'api.example.com')
            store.db.close()

    def test_approved_script_is_denied_if_its_hash_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            script = root / 'checked.sh'
            script.write_text('#!/bin/sh\necho first\n')
            store = Store(root / 'db')
            profile = store.profiles()[0]
            profile['config']['tools'] = [{
                'name': 'run_checked', 'handler': 'run_script', 'description': 'run',
                'scope': '.', 'enabled': True,
            }]
            store.save_profile(profile['config'], profile['id'])
            session = store.create_session('agent', profile['id'])
            job = store.submit(session['id'], 'run checked script')
            store.claim()
            tools = Tools(root, profile['config']['tools'])
            arguments = {'path': 'checked.sh', 'arguments': ''}
            rule = tools.approval_rule('run_checked', arguments)
            store.pause_for_approval(job['id'], {
                'messages': [], 'step': 1, 'response': {}, 'call_index': 0,
                'results': [], 'seconds': 0,
            }, {
                'call_id': 'call-script', 'step': 1, 'name': 'run_checked',
                'handler': 'run_script', 'arguments': arguments, 'rule': rule,
                'details': tools.approval_details('run_checked', rule), 'reason': 'Side effect',
            })
            approval = store.approvals(job['id'])[0]
            store.resolve_approval(approval['id'], 'approved')
            script.write_text('#!/bin/sh\necho changed\n')
            changed_rule = tools.approval_rule('run_checked', arguments)
            decision = ApprovalModule(store, store.job(job['id']),
                                      profile['config']['modules']['approvals']).before_tool({
                'writes': True, 'handler': 'run_script', 'call': {'id': 'call-script'},
                'arguments': arguments, 'approval_rule': changed_rule,
            })
            self.assertEqual(decision['action'], 'deny')
            self.assertIn('changed after approval', decision['reason'])
            store.db.close()

    def test_worker_records_queue_and_model_analytics(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Store(root / 'db')
            session = store.create_session('chat', store.profiles()[0]['id'])
            job = store.submit(session['id'], 'hello')

            def answer(_endpoint, _messages, _schemas, _config, _delta, on_metrics):
                on_metrics({'prompt_tokens': 24, 'completion_tokens': 7,
                            'total_tokens': 31, 'seconds': 0.25,
                            'finish_reason': 'stop'})
                return {'role': 'assistant', 'content': 'Hello.'}

            worker = Worker(store, root, 'http://unused')
            with patch('harness.engine.token_count', return_value=24), \
                    patch('harness.engine.complete', side_effect=answer):
                worker.process(store.claim())

            events = store.events(job['id'])
            self.assertTrue(all(event['created'] for event in events))
            claimed = next(event for event in events if event['kind'] == 'claimed')
            self.assertGreaterEqual(claimed['data']['queue_seconds'], 0)
            metrics = next(event for event in events if event['kind'] == 'model_metrics')
            self.assertEqual(metrics['data']['total_tokens'], 31)
            self.assertEqual(metrics['data']['finish_reason'], 'stop')
            store.db.close()

    def test_approval_pauses_and_resumes_without_repeating_model_call(self):
        responses = [
            {'role': 'assistant', 'content': None, 'tool_calls': [{
                'id': 'call-write', 'type': 'function', 'function': {
                    'name': 'write_file', 'arguments': '{"path":"result.txt","content":"done"}'}}]},
            {'role': 'assistant', 'content': 'Finished.'},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Store(root / 'db')
            session = store.create_session('agent', store.profiles()[0]['id'])
            job = store.submit(session['id'], 'write result.txt')
            worker = Worker(store, root, 'http://unused')
            with patch('harness.engine.token_count', return_value=10), \
                    patch('harness.engine.complete', side_effect=responses) as complete:
                worker.process(store.claim())
                paused = store.job(job['id'])
                self.assertEqual(paused['status'], 'waiting_approval')
                self.assertFalse((root / 'result.txt').exists())
                store.db.close()
                store = Store(root / 'db')
                approval = store.approvals(job['id'])[0]
                self.assertEqual(approval['status'], 'pending')
                store.resolve_approval(approval['id'], 'approved')
                worker = Worker(store, root, 'http://unused')
                worker.process(store.claim())
            self.assertEqual((root / 'result.txt').read_text(), 'done')
            self.assertEqual(store.job(job['id'])['status'], 'complete')
            self.assertEqual(complete.call_count, 2)
            tool = next(event for event in store.events(job['id']) if event['kind'] == 'tool_start')
            self.assertEqual(tool['data']['approval_id'], approval['id'])
            store.db.close()

    def test_denied_approval_returns_an_error_to_the_model(self):
        responses = [
            {'role': 'assistant', 'content': None, 'tool_calls': [{
                'id': 'call-delete', 'type': 'function', 'function': {
                    'name': 'write_file', 'arguments': '{"path":"blocked.txt","content":"no"}'}}]},
            {'role': 'assistant', 'content': 'The action was denied.'},
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Store(root / 'db')
            session = store.create_session('agent', store.profiles()[0]['id'])
            job = store.submit(session['id'], 'write blocked.txt')
            worker = Worker(store, root, 'http://unused')
            with patch('harness.engine.token_count', return_value=10), \
                    patch('harness.engine.complete', side_effect=responses):
                worker.process(store.claim())
                approval = store.approvals(job['id'])[0]
                store.resolve_approval(approval['id'], 'denied')
                worker.process(store.claim())
            self.assertFalse((root / 'blocked.txt').exists())
            tool = next(event for event in store.events(job['id']) if event['kind'] == 'tool_result')
            self.assertIn('denied by user', tool['data']['result'])
            self.assertEqual(store.job(job['id'])['status'], 'complete')
            store.db.close()

    def test_defaults_are_english(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp) / 'db')
            profile = store.profiles()[0]
            self.assertEqual(profile['config']['name'], 'File assistant')
            self.assertEqual(store.create_session('agent', profile['id'])['title'], 'New chat')
            store.db.close()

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



class ConfirmationDialogTest(unittest.TestCase):
    def test_destructive_actions_use_in_page_confirmation(self):
        web = Path(__file__).resolve().parents[1] / 'app' / 'harness' / 'web'
        html = (web / 'index.html').read_text(encoding='utf-8')
        script = (web / 'app.js').read_text(encoding='utf-8')
        self.assertIn('id="confirm-dialog"', html)
        self.assertIn('id="delete-all-profiles"', html)
        self.assertIn('function confirmDialog(message)', script)
        self.assertNotIn('confirm(t(', script)
        self.assertGreaterEqual(script.count('await confirmDialog('), 5)


if __name__ == '__main__':
    unittest.main()
