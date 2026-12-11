"""Profile validation, bounded context and a single durable job worker."""
import http.client
import json
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request

from .agent import CATALOG, SYSTEM, Tools, complete, default_tools
from .modules import build_modules, default_module_config, migrate_module_config, validate_module_config
from .runner_client import runner_from_env


def default_config():
    return dict(name='File assistant', system=SYSTEM, max_steps=10, max_tokens=768,
                context_tokens=8192, temperature=1.0, writable=True, tools=default_tools(),
                modules=default_module_config())


def migrate_config(config):
    migrated = json.loads(json.dumps(config))
    migrated['modules'] = migrate_module_config(migrated.get('modules') or {})
    return migrated


def validate_config(config, workspace):
    if not isinstance(config, dict):
        raise ValueError('Configuration must be a JSON object')
    config = migrate_config(config)
    config['modules'] = validate_module_config(config['modules'])
    for key, low, high in [('max_steps', 1, 20), ('max_tokens', 128, 2048),
                           ('context_tokens', 1024, 8192)]:
        if type(config.get(key)) is not int or not low <= config[key] <= high:
            raise ValueError(f'{key}: allowed range is {low}–{high}')
    if config['max_tokens'] + 128 >= config['context_tokens']:
        raise ValueError('Context must exceed the response limit by at least 128 tokens')
    if type(config.get('temperature')) not in (int, float) or not 0 <= config['temperature'] <= 1.5:
        raise ValueError('temperature: allowed range is 0–1.5')
    if type(config.get('writable')) is not bool:
        raise ValueError('writable must be true or false')
    for key, maximum in [('name', 80), ('system', 8000)]:
        if not isinstance(config.get(key), str) or not 1 <= len(config[key].strip()) <= maximum:
            raise ValueError(f'{key}: text between 1 and {maximum} characters is required')
    definitions = config.get('tools')
    if not isinstance(definitions, list) or len(definitions) > 32:
        raise ValueError('A profile can contain at most 32 tools')
    names = set()
    boundary = Tools(workspace, [])
    for definition in definitions:
        if not isinstance(definition, dict):
            raise ValueError('Tool definition must be a JSON object')
        name = definition.get('name', '')
        if not isinstance(name, str) or not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]{0,47}', name) or name in names:
            raise ValueError('Tool names must be unique and use letters, digits and underscores')
        names.add(name)
        if definition.get('handler') not in CATALOG:
            raise ValueError('Unknown tool operation')
        if type(definition.get('enabled')) is not bool:
            raise ValueError('enabled must be true or false')
        if not isinstance(definition.get('description'), str) or not 1 <= len(definition['description']) <= 1000:
            raise ValueError('Tool description must contain 1–1000 characters')
        if not isinstance(definition.get('scope'), str):
            raise ValueError('Scope must be a relative path')
        scope = boundary.path(definition['scope'])
        if not scope.is_dir():
            raise ValueError(f'Scope directory does not exist: {definition["scope"]}')
    return config


def fit_context(messages, context_tokens, max_tokens, count_tokens):
    fitted = list(messages)
    dropped = 0
    budget = context_tokens - max_tokens - 128
    while True:
        count = count_tokens(fitted)
        if count <= budget:
            return fitted, count, dropped
        user_positions = [i for i, message in enumerate(fitted) if message['role'] == 'user']
        if len(user_positions) < 2:
            raise ValueError('The current turn does not fit in context. Shorten the request/response limit or start a new chat.')
        del fitted[user_positions[0]:user_positions[1]]
        dropped += 1


def token_count(endpoint, messages, schemas, api_key=None, llama_extensions=True):
    if not llama_extensions:
        serialized = json.dumps({'messages': messages, 'tools': schemas}, ensure_ascii=False)
        return max(1, (len(serialized.encode('utf-8')) + 2) // 3)
    base = endpoint.removesuffix('/v1').rstrip('/')

    def post(path, payload):
        headers = {'Content-Type': 'application/json'}
        if api_key:
            headers['Authorization'] = 'Bearer ' + api_key
        req = urllib.request.Request(base + path, data=json.dumps(payload).encode(), headers=headers)
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.load(response)

    prompt = post('/apply-template', dict(messages=messages, tools=schemas,
                                          add_generation_prompt=True,
                                          chat_template_kwargs={'enable_thinking': False}))['prompt']
    return len(post('/tokenize', dict(content=prompt, add_special=False))['tokens'])


class Cancelled(RuntimeError):
    pass


TOOL_ERRORS = (ValueError, KeyError, TypeError, OSError, Cancelled,
               subprocess.SubprocessError, http.client.HTTPException)


class Worker:
    def __init__(self, store, workspace, endpoint, per_user=False):
        self.store, self.workspace, self.endpoint = store, workspace, endpoint
        self.per_user = per_user
        self.stopping = threading.Event()
        self.thread = threading.Thread(target=self.loop, name='model-worker', daemon=True)

    def start(self):
        self.thread.start()

    def loop(self):
        while not self.stopping.is_set():
            job = self.store.claim()
            if job is None:
                self.stopping.wait(0.25)
                continue
            self.process(job)

    def record_result(self, modules, jid, step, call, handler, result, seconds):
        name = call['function']['name']
        self.store.event(jid, 'tool_result', {'step': step, 'id': call['id'], 'name': name, 'result': result})
        modules.notify('tool_finished', {
            'step': step, 'call_id': call['id'], 'name': name, 'handler': handler,
            'seconds': round(seconds, 3), 'result_bytes': len(str(result).encode('utf-8')),
            'status': 'error' if str(result).startswith('ERROR:') else 'ok'})
        return {'role': 'tool', 'tool_call_id': call['id'], 'content': result}

    def refuse(self, job, messages, started, previous_seconds, text):
        answer = {'role': 'assistant', 'content': text}
        self.store.event(job['id'], 'assistant', dict(step=1, message=answer))
        messages.append(answer)
        self.store.finish(job['id'], 'complete', messages,
                          seconds=round(previous_seconds + time.monotonic() - started, 3), steps=1)

    def process(self, job):
        store, jid = self.store, job['id']
        config = migrate_config(job['config'])
        job = {**job, 'config': config}
        connection = config.get('model_connection') or {'endpoint': self.endpoint, 'model': 'local-agent'}
        endpoint, model = connection['endpoint'], connection['model']
        api_key = store.model_api_key(connection, job['user_id'])
        llama_extensions = endpoint == self.endpoint
        model_settings = {**config, '_api_key': api_key, '_llama_extensions': llama_extensions}
        resume = job.get('runtime')
        gate_resumed = bool(resume and resume.get('gate'))
        messages = (resume['messages'] if resume else
                    self.store.session(job['session_id'], job['user_id'])['messages'] + [
                        {'role': 'user', 'content': job['prompt']}])
        workspace = self.workspace
        if self.per_user:
            workspace = self.workspace / 'users' / job['user_id']
        workspace.mkdir(parents=True, exist_ok=True)
        previous_seconds = resume.get('seconds', 0) if resume else 0
        started = time.monotonic()

        last_cancel_check = 0.0

        def check_cancel(force=False):
            nonlocal last_cancel_check
            now = time.monotonic()
            if not force and now - last_cancel_check < 0.5:
                return
            last_cancel_check = now
            if self.stopping.is_set() or store.job(jid, job['user_id'])['cancel_requested']:
                raise Cancelled('Run stopped')

        try:
            modules = build_modules(store, job)
            needs_runner = any(tool.get('handler') == 'run_script' for tool in config['tools'])
            tools = Tools(workspace, config['tools'], config['writable'], mcp=modules.find('mcp'),
                          runner=runner_from_env(job['user_id']) if needs_runner else None)
            schemas = tools.schemas if job['mode'] == 'agent' else []
            if not resume and not gate_resumed:
                store.event(jid, 'start', dict(mode=job['mode'], config=config))
            gate = modules.find('input_gate')
            if gate_resumed:
                approval = store.approval_for_call(jid, 'input_gate')
                if approval is None or approval['status'] != 'approved':
                    store.event(jid, 'policy_denied', dict(step=1, call_id='input_gate', handler='input_gate',
                                                           reason='the operator denied the flagged request'))
                    return self.refuse(job, messages, started, previous_seconds,
                                       'The request was blocked by the operator (HITL input gate).')
            elif gate is not None and not resume:
                verdict = gate.classify(endpoint, job['prompt'], model, api_key, llama_extensions)
                flagged = gate.flagged(verdict)
                store.event(jid, 'input_gate', dict(verdict, flagged=flagged, on_flag=gate.config['on_flag']))
                text = (f'{verdict["classifier"]} classifier: {verdict["verdict"]} '
                        f'({verdict["confidence"]:.2f}), {verdict["reason"]}')
                if flagged and gate.config['on_flag'] == 'block':
                    store.event(jid, 'policy_denied', dict(step=1, call_id='', handler='input_gate', reason=text))
                    return self.refuse(job, messages, started, previous_seconds,
                                       f'The request was blocked by the HITL input gate: {text}')
                if flagged:
                    runtime = dict(messages=messages, step=1, gate=True,
                                   seconds=previous_seconds + time.monotonic() - started)
                    store.pause_for_approval(jid, runtime, dict(
                        call_id='input_gate', step=1, name='input_gate', handler='input_gate',
                        arguments={'message': job['prompt']}, rule={}, details={},
                        reason=f'The classifier flagged this request for the operator: {text}'))
                    return
            if gate_resumed:
                resume = None  # the operator approved: continue as a fresh run
            step = resume['step'] if resume else 1
            limit = config['max_steps'] if schemas else 1
            while step <= limit:
                check_cancel()
                if resume:
                    response = resume['response']
                    safe_response = response
                    results = resume['results']
                    call_start = resume['call_index']
                    resume = None
                else:
                    model_messages = modules.sanitize_messages(messages)
                    request, count, dropped = fit_context(
                        [{'role': 'system', 'content': config['system']}, *model_messages],
                        config['context_tokens'], config['max_tokens'],
                        lambda m: token_count(endpoint, m, schemas, api_key, llama_extensions))
                    store.event(jid, 'context', dict(step=step, tokens=count,
                                                   limit=config['context_tokens'], dropped=dropped))
                    pending_delta = ''
                    last_update = 0

                    def delta(text, step=step):
                        nonlocal pending_delta, last_update
                        pending_delta += text
                        now = time.monotonic()
                        if now - last_update > 0.12:
                            check_cancel()
                            if pending_delta:
                                store.event(jid, 'delta', dict(step=step, content=pending_delta))
                                pending_delta = ''
                            last_update = now

                    def model_metrics(metrics, step=step):
                        modules.notify('model_metrics', dict(step=step, **metrics))

                    response = complete(endpoint, request, schemas, model_settings, delta, model_metrics)
                    safe_response = modules.sanitize_response(response)
                    if pending_delta:
                        store.event(jid, 'delta', dict(step=step, content=pending_delta))
                    check_cancel()
                    store.event(jid, 'assistant', dict(step=step, message=safe_response))
                    results, call_start = [], 0
                calls = response.get('tool_calls') or []
                safe_calls = safe_response.get('tool_calls') or []
                if not calls:
                    if not (response.get('content') or '').strip():
                        raise RuntimeError('The model returned an empty response')
                    messages.append(safe_response)
                    seconds = previous_seconds + time.monotonic() - started
                    store.finish(jid, 'complete', messages, seconds=round(seconds, 3), steps=step)
                    return
                for index in range(call_start, len(calls)):
                    call = calls[index]
                    fn = call['function']
                    safe_fn = safe_calls[index]['function']
                    definition = tools.definitions.get(fn['name'])
                    handler = definition['handler'] if definition else fn['name']
                    writes = bool(CATALOG.get(handler, {}).get('writes'))
                    try:
                        arguments = json.loads(fn['arguments'])
                        if not isinstance(arguments, dict):
                            raise TypeError('arguments must be a JSON object')
                    except (TypeError, json.JSONDecodeError) as exc:
                        store.event(jid, 'tool_start', dict(step=step, id=call['id'], **safe_fn, handler=handler))
                        results.append(self.record_result(
                            modules, jid, step, call, handler, f'ERROR: Invalid tool arguments: {exc}', 0))
                        continue
                    if definition is None:
                        store.event(jid, 'policy_denied', dict(
                            step=step, call_id=call['id'], handler=handler,
                            reason=f'tool is not in the profile whitelist: {fn["name"]}'))
                    try:
                        approval_rule = tools.approval_rule(fn['name'], arguments)
                        context = dict(job=job, step=step, call=call, name=fn['name'], handler=handler,
                                       arguments=arguments, writes=writes, approval_rule=approval_rule)
                        decision = modules.before_tool(context)
                    except TOOL_ERRORS as exc:
                        store.event(jid, 'tool_start', dict(step=step, id=call['id'], **safe_fn, handler=handler))
                        results.append(self.record_result(
                            modules, jid, step, call, handler, f'ERROR: {exc}', 0))
                        continue
                    if decision['action'] == 'pause':
                        seconds = previous_seconds + time.monotonic() - started
                        runtime = dict(messages=messages, step=step, response=safe_response,
                                       call_index=index, results=results, seconds=seconds)
                        details = modules.sanitize_approval_details(
                            tools.approval_details(fn['name'], approval_rule))
                        store.pause_for_approval(jid, runtime, dict(
                            call_id=call['id'], step=step, name=fn['name'], handler=handler,
                            arguments=context['arguments'], rule=approval_rule,
                            details=details, reason=decision['reason']))
                        return
                    store.event(jid, 'tool_start', dict(step=step, id=call['id'], **safe_fn,
                                                       handler=handler, approval_id=decision.get('approval_id')))
                    tool_started = time.monotonic()
                    context['executed'] = False
                    try:
                        check_cancel()
                        if decision['action'] == 'deny':
                            result = f'ERROR: {decision["reason"]}'
                        else:
                            context['executed'] = True
                            result = tools.execute(fn['name'], context['arguments'], context.get('allowed_tables'))
                    except TOOL_ERRORS as exc:
                        result = f'ERROR: {exc}'
                    results.append(self.record_result(
                        modules, jid, step, call, handler, modules.after_tool(context, result),
                        time.monotonic() - tool_started))
                messages.extend([safe_response, *results])
                check_cancel()
                step += 1
            raise RuntimeError(f'Model call limit reached: {config["max_steps"]}')
        except Exception as exc:
            error = str(exc)
            if isinstance(exc, urllib.error.HTTPError):
                error += ': ' + exc.read(2000).decode(errors='replace')
            store.event(jid, 'error', dict(message=error))
            seconds = previous_seconds + time.monotonic() - started
            store.finish(jid, 'cancelled' if isinstance(exc, Cancelled) else 'error', messages,
                         seconds=round(seconds, 3))
