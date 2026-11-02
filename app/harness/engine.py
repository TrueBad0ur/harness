"""Profile validation, bounded context and a single durable job worker."""
import json
import re
import threading
import time
import urllib.error
import urllib.request

from .agent import CATALOG, SYSTEM, Tools, complete, default_tools


def default_config():
    return dict(name='File assistant', system=SYSTEM, max_steps=10, max_tokens=768,
                context_tokens=8192, temperature=1.0, writable=True, tools=default_tools())


def validate_config(config, workspace):
    if not isinstance(config, dict):
        raise ValueError('Configuration must be a JSON object')
    config = json.loads(json.dumps(config))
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


def token_count(endpoint, messages, schemas):
    base = endpoint.removesuffix('/v1').rstrip('/')

    def post(path, payload):
        req = urllib.request.Request(base + path, data=json.dumps(payload).encode(),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.load(response)

    prompt = post('/apply-template', dict(messages=messages, tools=schemas,
                                          add_generation_prompt=True,
                                          chat_template_kwargs={'enable_thinking': False}))['prompt']
    return len(post('/tokenize', dict(content=prompt, add_special=False))['tokens'])


class Cancelled(RuntimeError):
    pass


class Worker:
    def __init__(self, store, workspace, endpoint):
        self.store, self.workspace, self.endpoint = store, workspace, endpoint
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

    def process(self, job):
        store, jid = self.store, job['id']
        config = job['config']
        messages = self.store.session(job['session_id'])['messages'] + [
            {'role': 'user', 'content': job['prompt']}]
        started = time.monotonic()

        def check_cancel():
            if self.stopping.is_set() or store.job(jid)['cancel_requested']:
                raise Cancelled('Run stopped')

        try:
            tools = Tools(self.workspace, config['tools'], config['writable'])
            schemas = tools.schemas if job['mode'] == 'agent' else []
            store.event(jid, 'start', dict(mode=job['mode'], config=config))
            for step in range(1, (config['max_steps'] if schemas else 1) + 1):
                check_cancel()
                request, count, dropped = fit_context(
                    [{'role': 'system', 'content': config['system']}, *messages],
                    config['context_tokens'], config['max_tokens'],
                    lambda m: token_count(self.endpoint, m, schemas))
                store.event(jid, 'context', dict(step=step, tokens=count,
                                               limit=config['context_tokens'], dropped=dropped))
                pending_delta = ''
                last_update = 0

                def delta(text):
                    nonlocal pending_delta, last_update
                    pending_delta += text
                    now = time.monotonic()
                    if now - last_update > 0.12:
                        check_cancel()
                        if pending_delta:
                            store.event(jid, 'delta', dict(step=step, content=pending_delta))
                            pending_delta = ''
                        last_update = now

                response = complete(self.endpoint, request, schemas, config, delta)
                if pending_delta:
                    store.event(jid, 'delta', dict(step=step, content=pending_delta))
                check_cancel()
                store.event(jid, 'assistant', dict(step=step, message=response))
                calls = response.get('tool_calls') or []
                if not calls:
                    if not (response.get('content') or '').strip():
                        raise RuntimeError('The model returned an empty response')
                    messages.append(response)
                    store.finish(jid, 'complete', messages, seconds=round(time.monotonic() - started, 3), steps=step)
                    return
                results = []
                for call in calls:
                    fn = call['function']
                    store.event(jid, 'tool_start', dict(step=step, id=call['id'], **fn))
                    try:
                        check_cancel()
                        result = tools.execute(fn['name'], json.loads(fn['arguments']))
                    except (ValueError, KeyError, TypeError, OSError, Cancelled) as exc:
                        result = f'ERROR: {exc}'
                    store.event(jid, 'tool_result', dict(step=step, id=call['id'], name=fn['name'], result=result))
                    results.append({'role': 'tool', 'tool_call_id': call['id'], 'content': result})
                messages.extend([response, *results])
                check_cancel()
            raise RuntimeError(f'Model call limit reached: {config["max_steps"]}')
        except Exception as exc:
            error = str(exc)
            if isinstance(exc, urllib.error.HTTPError):
                error += ': ' + exc.read(2000).decode(errors='replace')
            store.event(jid, 'error', dict(message=error))
            store.finish(jid, 'cancelled' if isinstance(exc, Cancelled) else 'error', messages,
                         seconds=round(time.monotonic() - started, 3))
