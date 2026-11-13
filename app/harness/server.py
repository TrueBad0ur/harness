"""Shared, unauthenticated LAN UI for the harness. No third-party Python packages."""
import gzip
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .agent import CATALOG
from .engine import Worker, validate_config
from .httpcommon import BoundedThreadingHTTPServer, allowed_hosts_from_env, host_allowed
from .model_connection import inspect_connection, validate_connection
from .store import Store

ROOT = Path(__file__).resolve().parent
WORKSPACE = Path(os.environ.get('WORKSPACE', ROOT / 'workspace')).resolve()
DATA = Path(os.environ.get('DATA_DIR', ROOT / 'data'))
ENDPOINT = os.environ.get('MODEL_ENDPOINT', 'http://127.0.0.1:18080/v1')
MODEL_NAME = os.environ.get('MODEL_NAME', 'Local model')
MODEL_ID = os.environ.get('MODEL_ID', 'local-agent')
DEFAULT_MODEL_CONNECTION = validate_connection(dict(name=MODEL_NAME, endpoint=ENDPOINT, model=MODEL_ID))
ALLOWED_HOSTS = allowed_hosts_from_env()


_static = {}
_UNSET = object()


def model_payload(store, connection=None, api_key=_UNSET):
    connection = connection or store.model_connection() or DEFAULT_MODEL_CONNECTION
    if api_key is _UNSET:
        api_key = store.model_api_key(connection)
    status = inspect_connection(connection, api_key)
    public = {key: connection[key] for key in ['name', 'endpoint', 'model']}
    bundled = public == DEFAULT_MODEL_CONNECTION
    runtime = dict(source='bundled' if bundled else 'external')
    if bundled:
        runtime.update(file=os.environ.get('MODEL_FILE', ''), device=os.environ.get('GPU_DEVICE', ''),
                       context_size=int(os.environ.get('MODEL_CONTEXT_SIZE', '8192')))
    return dict(public, **status, api_key_set=bool(api_key), slots=1,
                api='OpenAI-compatible', runtime=runtime)


def model_form(store, body):
    if not isinstance(body, dict) or set(body) - {'name', 'endpoint', 'model', 'api_key', 'clear_api_key'}:
        raise ValueError('Model connection has unknown fields')
    connection = validate_connection({key: body.get(key) for key in ['name', 'endpoint', 'model']})
    api_key = body.get('api_key', '')
    clear = body.get('clear_api_key', False)
    if not isinstance(api_key, str) or len(api_key) > 4096 or '\r' in api_key or '\n' in api_key:
        raise ValueError('API key must be a single line of at most 4096 characters')
    if type(clear) is not bool:
        raise ValueError('clear_api_key must be true or false')
    current = store.model_connection() or {}
    reusable = store.model_api_key(current) if current.get('endpoint') == connection['endpoint'] else None
    effective_key = None if clear else api_key or reusable
    return connection, api_key or None, clear, effective_key


def static_asset(filename):
    """Return (raw, gzipped) bytes of a web asset, re-read only when the file changes."""
    path = ROOT / 'web' / filename
    mtime = path.stat().st_mtime_ns
    cached = _static.get(filename)
    if cached is None or cached[0] != mtime:
        raw = path.read_bytes()
        cached = _static[filename] = (mtime, raw, gzip.compress(raw, 6, mtime=0))
    return cached[1], cached[2]


def request_policy(host, origin=None, allowed_hosts=None):
    if not host_allowed(host, ALLOWED_HOSTS if allowed_hosts is None else allowed_hosts):
        return 421, 'The requested host is not configured for this service'
    if origin:
        try:
            parsed_origin = urlsplit(origin)
        except ValueError:
            return 403, 'The request must originate from this site'
        if parsed_origin.scheme not in {'http', 'https'} or parsed_origin.netloc.lower() != host.lower():
            return 403, 'The request must originate from this site'
    return None


class WebServer(BoundedThreadingHTTPServer):
    def __init__(self, address, handler):
        self.stream_slots = threading.BoundedSemaphore(16)
        super().__init__(address, handler)


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def enforce_request_policy(self, include_origin=False):
        rejected = request_policy(self.headers.get('Host'),
                                  self.headers.get('Origin') if include_origin else None)
        if rejected:
            status, message = rejected
            self.send_json({'error': message}, status)
            return False
        return True

    def internal_error(self, method, exc):
        self.log_error('%s failed: %r', method, exc)
        self.send_json({'error': 'The request could not be completed'}, 500)

    def method_not_allowed(self):
        body = b'' if self.command == 'HEAD' else b'{"error": "Method not allowed"}'
        self.send_bytes(body, 'application/json; charset=utf-8', 405, extra={'Allow': 'GET, POST, DELETE'})

    do_HEAD = do_PUT = do_PATCH = do_OPTIONS = method_not_allowed

    def send_json(self, data, status=200):
        self.send_bytes(json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8', status)

    def send_asset(self, filename, content_type):
        raw, packed = static_asset(filename)
        if 'gzip' in self.headers.get('Accept-Encoding', ''):
            return self.send_bytes(packed, content_type, extra={'Content-Encoding': 'gzip', 'Vary': 'Accept-Encoding'})
        return self.send_bytes(raw, content_type, extra={'Vary': 'Accept-Encoding'})

    def send_bytes(self, body, content_type, status=200, extra=None):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        for name, value in (extra or {}).items():
            self.send_header(name, value)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('X-Frame-Options', 'DENY')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    @property
    def store(self):
        return self.server.store

    def do_GET(self):
        if not self.enforce_request_policy():
            return
        parts = urlsplit(self.path).path.strip('/').split('/')
        try:
            static = {'': ('index.html', 'text/html'), 'app.js': ('app.js', 'text/javascript'),
                      'style.css': ('style.css', 'text/css')}
            if len(parts) == 1 and parts[0] in static:
                filename, mime = static[parts[0]]
                return self.send_asset(filename, mime + '; charset=utf-8')
            if parts[0] in {'chat', 'workshop', 'internals', 'logs'} and len(parts) <= 2:
                return self.send_asset('index.html', 'text/html; charset=utf-8')
            if parts == ['api', 'health']:
                return self.send_json({'status': 'ok', 'worker_alive': self.server.worker.thread.is_alive()})
            if parts == ['api', 'model']:
                return self.send_json(model_payload(self.store))
            if parts == ['api', 'state']:
                directories = ['.']
                pending = [WORKSPACE]
                while pending and len(directories) < 200:
                    try:
                        with os.scandir(pending.pop(0)) as scan:
                            entries = sorted(scan, key=lambda item: item.name)
                    except OSError:  # e.g. a directory made unreadable with the chmod tool
                        continue
                    for entry in entries:
                        if entry.is_dir(follow_symlinks=False) and len(directories) < 200:
                            directories.append(str(Path(entry.path).relative_to(WORKSPACE)))
                            pending.append(entry.path)
                return self.send_json(dict(profiles=self.store.profiles(), sessions=self.store.sessions(),
                                           queue=self.store.queue(), catalog=CATALOG, directories=directories))
            if parts == ['api', 'jobs']:
                query = parse_qs(urlsplit(self.path).query)
                limit = min(max(int(query.get('limit', ['20'])[0]), 1), 100)
                before = int(query['before'][0]) if 'before' in query else None
                jobs, has_more = self.store.jobs_page(limit, before)
                return self.send_json(dict(jobs=jobs, has_more=has_more, summary=self.store.log_summary()))
            if len(parts) == 3 and parts[:2] == ['api', 'sessions']:
                query = parse_qs(urlsplit(self.path).query)
                limit = min(max(int(query.get('limit', ['20'])[0]), 1), 100)
                before = int(query['before'][0]) if 'before' in query else None
                session = self.store.session(parts[2])
                jobs, has_more = self.store.session_page(parts[2], limit, before)
                return self.send_json(dict(session=session, jobs=jobs, has_more=has_more))
            if len(parts) == 4 and parts[:2] == ['api', 'jobs'] and parts[3] == 'stream':
                return self.stream(int(parts[2]))
            if len(parts) == 4 and parts[:2] == ['api', 'jobs'] and parts[3] == 'audit':
                self.store.job(int(parts[2]))
                return self.send_json(self.store.verify_events(int(parts[2])))
            self.send_json({'error': 'Not found'}, 404)
        except KeyError:
            self.send_json({'error': 'Not found'}, 404)
        except ValueError as exc:
            self.send_json({'error': str(exc)}, 400)
        except Exception as exc:
            self.internal_error('GET', exc)

    def stream(self, jid):
        if not self.server.stream_slots.acquire(blocking=False):
            return self.send_json({'error': 'Too many event streams'}, 503)
        try:
            return self._stream(jid)
        finally:
            self.server.stream_slots.release()

    def _stream(self, jid):
        self.store.job(jid)
        after = int(self.headers.get('Last-Event-ID', '0'))
        if after < 0:
            raise ValueError('Invalid event id')
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('X-Accel-Buffering', 'no')
        self.end_headers()
        heartbeat = time.monotonic()
        deadline = time.monotonic() + 300
        try:
            while True:
                if time.monotonic() >= deadline:
                    return
                events = self.store.events(jid, after)
                for event in events:
                    payload = json.dumps(event, ensure_ascii=False)
                    self.wfile.write(f'id: {event["id"]}\ndata: {payload}\n\n'.encode())
                    after = event['id']
                if events:
                    self.wfile.flush()
                    if events[-1]['kind'] == 'done':
                        return
                if not events and self.store.job(jid)['status'] not in ['queued', 'running', 'waiting_approval']:
                    return
                if time.monotonic() - heartbeat > 10:
                    self.wfile.write(b': heartbeat\n\n')
                    self.wfile.flush()
                    heartbeat = time.monotonic()
                time.sleep(0.2)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_POST(self):
        try:
            if not self.enforce_request_policy(include_origin=True):
                return
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 128000:
                raise ValueError('Invalid request size')
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError('Incomplete request body')
            body = json.loads(raw)
            if not isinstance(body, dict):
                raise ValueError('Expected a JSON object')
            parts = urlsplit(self.path).path.strip('/').split('/')
            if parts == ['api', 'profiles']:
                config = validate_config(body['config'], WORKSPACE)
                return self.send_json(self.store.save_profile(config, body.get('id')))
            if parts == ['api', 'model', 'test']:
                connection, _, _, effective_key = model_form(self.store, body)
                return self.send_json(model_payload(self.store, connection, effective_key))
            if parts == ['api', 'model']:
                connection, api_key, clear, _ = model_form(self.store, body)
                saved = self.store.save_model_connection(connection, api_key, clear)
                return self.send_json(model_payload(self.store, saved))
            if parts == ['api', 'sessions']:
                return self.send_json(self.store.create_session(body['mode'], body['profile_id'], body.get('title'),
                                                                   body.get('kind', ''), body.get('brief')), 201)
            if len(parts) == 4 and parts[:2] == ['api', 'sessions'] and parts[3] == 'outcome':
                self.store.set_outcome(parts[2], body['kind'], body['actual'], body.get('brief'))
                return self.send_json({'ok': True})
            if len(parts) == 4 and parts[:2] == ['api', 'sessions'] and parts[3] == 'messages':
                return self.send_json(self.store.submit(parts[2], body['content']), 202)
            if len(parts) == 4 and parts[:2] == ['api', 'jobs'] and parts[3] == 'cancel':
                self.store.cancel(int(parts[2]))
                return self.send_json({'ok': True})
            if len(parts) == 3 and parts[:2] == ['api', 'approvals']:
                result = self.store.resolve_approval(int(parts[2]), body['decision'])
                return self.send_json({'ok': True, **result})
            self.send_json({'error': 'Not found'}, 404)
        except KeyError as exc:
            self.send_json({'error': f'Missing field or record: {exc}'}, 400)
        except ValueError as exc:
            self.send_json({'error': str(exc)}, 400)
        except TypeError:
            self.send_json({'error': 'Invalid request data'}, 400)
        except Exception as exc:
            self.internal_error('POST', exc)

    def do_DELETE(self):
        if not self.enforce_request_policy(include_origin=True):
            return
        parts = urlsplit(self.path).path.strip('/').split('/')
        try:
            if len(parts) == 3 and parts[:2] == ['api', 'sessions']:
                self.store.delete_session(parts[2])
            elif len(parts) == 3 and parts[:2] == ['api', 'profiles']:
                self.store.delete_profile(parts[2])
            else:
                return self.send_json({'error': 'Not found'}, 404)
            self.send_json({'ok': True})
        except KeyError:
            self.send_json({'error': 'Not found'}, 404)
        except ValueError as exc:
            self.send_json({'error': str(exc)}, 409)
        except TypeError:
            self.send_json({'error': 'Invalid request data'}, 400)
        except Exception as exc:
            self.internal_error('DELETE', exc)


if __name__ == '__main__':
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    DATA.chmod(0o700)
    store = Store(DATA / 'harness.sqlite3', DEFAULT_MODEL_CONNECTION)
    worker = Worker(store, WORKSPACE, ENDPOINT)
    http = WebServer(('0.0.0.0', 18081), Handler)
    http.store, http.worker = store, worker
    worker.start()
    print('Harness web listening on :18081', flush=True)
    try:
        http.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        worker.stopping.set()
        worker.thread.join(timeout=3)
        http.server_close()
