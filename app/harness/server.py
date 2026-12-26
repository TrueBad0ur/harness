"""Multi-user LAN UI for the harness. No third-party Python packages."""
import gzip
import hmac
import json
import os
import re
import shutil
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .agent import CATALOG
from .auth import LoginThrottle, new_token, token_hash, verify_password
from .engine import Worker, validate_config
from .httpcommon import BoundedThreadingHTTPServer, allowed_hosts_from_env, host_allowed
from .model_connection import (allowed_model_hosts, endpoint_allowed, inspect_connection,
                               validate_connection)
from .store import Store

ROOT = Path(__file__).resolve().parent
WORKSPACE = Path(os.environ.get('WORKSPACE', ROOT / 'workspace')).resolve()
DATA = Path(os.environ.get('DATA_DIR', ROOT / 'data'))
USERS_WORKSPACE = WORKSPACE / 'users'
ENDPOINT = os.environ.get('MODEL_ENDPOINT', 'http://127.0.0.1:18080/v1')
MODEL_NAME = os.environ.get('MODEL_NAME', 'Local model')
MODEL_ID = os.environ.get('MODEL_ID', 'local-agent')
DEFAULT_MODEL_CONNECTION = validate_connection(dict(name=MODEL_NAME, endpoint=ENDPOINT, model=MODEL_ID))
ALLOWED_HOSTS = allowed_hosts_from_env()
TIMEZONE = os.environ.get('TIMEZONE') or os.environ.get('TZ') or 'Europe/Moscow'
MODEL_HOSTS = allowed_model_hosts()
SESSION_COOKIE = 'harness_session'
SESSION_TTL = int(os.environ.get('SESSION_TTL_SECONDS', '604800'))
PROXY_AUTH_SECRET = os.environ.get('HARNESS_PROXY_AUTH_SECRET', '')
PROXY_ADMIN_GROUP = os.environ.get('HARNESS_ADMIN_GROUP', 'harness-admins')
LOGIN_THROTTLE = LoginThrottle()


_static = {}
_UNSET = object()
USER_PATH = re.compile(r'[0-9a-f]{12,32}')


def user_workspace(user_id):
    if not USER_PATH.fullmatch(user_id or ''):
        raise ValueError('Invalid user workspace')
    path = USERS_WORKSPACE / user_id
    path.mkdir(parents=True, exist_ok=True)
    path.chmod(0o700)
    return path


def public_user(user):
    return {key: user[key] for key in ('id', 'username', 'role', 'created')} if user else None


def model_payload(store, connection=None, api_key=_UNSET, user_id=None):
    connection = connection or store.model_connection(user_id) or DEFAULT_MODEL_CONNECTION
    if api_key is _UNSET:
        api_key = store.model_api_key(connection, user_id)
    status = inspect_connection(connection, api_key)
    public = {key: connection[key] for key in ['name', 'endpoint', 'model']}
    bundled = public == DEFAULT_MODEL_CONNECTION
    runtime = dict(source='bundled' if bundled else 'external')
    if bundled:
        runtime.update(file=os.environ.get('MODEL_FILE', ''), device=os.environ.get('GPU_DEVICE', ''),
                       context_size=int(os.environ.get('MODEL_CONTEXT_SIZE', '8192')))
    return dict(public, **status, api_key_set=bool(api_key), slots=1,
                api='OpenAI-compatible', runtime=runtime)


def model_form(store, body, user_id=None):
    if not isinstance(body, dict) or set(body) - {'name', 'endpoint', 'model', 'api_key', 'clear_api_key'}:
        raise ValueError('Model connection has unknown fields')
    connection = validate_connection({key: body.get(key) for key in ['name', 'endpoint', 'model']})
    if not endpoint_allowed(connection, MODEL_HOSTS):
        raise ValueError('Model endpoint host is not in MODEL_ALLOWED_HOSTS')
    api_key = body.get('api_key', '')
    clear = body.get('clear_api_key', False)
    if not isinstance(api_key, str) or len(api_key) > 4096 or '\r' in api_key or '\n' in api_key:
        raise ValueError('API key must be a single line of at most 4096 characters')
    if type(clear) is not bool:
        raise ValueError('clear_api_key must be true or false')
    current = store.model_connection(user_id) or {}
    reusable = (store.model_api_key(current, user_id)
                if current.get('endpoint') == connection['endpoint'] else None)
    effective_key = None if clear else api_key or reusable
    return connection, api_key or None, clear, effective_key


def pagination(path):
    query = parse_qs(urlsplit(path).query)
    limit = min(max(int(query.get('limit', ['20'])[0]), 1), 100)
    before = int(query['before'][0]) if 'before' in query else None
    return limit, before


def static_asset(filename):
    """Return (raw, gzipped) bytes of a web asset, re-read only when the file changes."""
    path = ROOT / 'web' / filename
    mtime = path.stat().st_mtime_ns
    cached = _static.get(filename)
    if cached is None or cached[0] != mtime:
        raw = path.read_bytes()
        cached = _static[filename] = (mtime, raw, gzip.compress(raw, 6, mtime=0))
    return cached[1], cached[2]


def request_policy(host, origin=None, allowed_hosts=None, forwarded_host=None):
    if not host_allowed(host, ALLOWED_HOSTS if allowed_hosts is None else allowed_hosts):
        return 421, 'The requested host is not configured for this service'
    if origin:
        try:
            parsed_origin = urlsplit(origin)
        except ValueError:
            return 403, 'The request must originate from this site'
        accepted = {host.lower()}
        if forwarded_host:
            accepted.add(forwarded_host.lower())
        if parsed_origin.scheme not in {'http', 'https'} or parsed_origin.netloc.lower() not in accepted:
            return 403, 'The request must originate from this site'
    return None


class WebServer(BoundedThreadingHTTPServer):
    auth_required = True

    def __init__(self, address, handler):
        self.stream_slots = threading.BoundedSemaphore(16)
        super().__init__(address, handler)


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(15)

    def cookie_token(self):
        raw = self.headers.get('Cookie', '')
        for part in raw.split(';'):
            name, _, value = part.strip().partition('=')
            if name == SESSION_COOKIE:
                return value
        return None

    def proxy_identity(self):
        provided = self.headers.get('X-HARNESS-Proxy-Secret', '')
        if not PROXY_AUTH_SECRET or not provided or not hmac.compare_digest(provided, PROXY_AUTH_SECRET):
            return None
        email = self.headers.get('X-Authentik-Email', '').strip().lower()
        if not email:
            return None
        groups = [group.strip() for group in self.headers.get('X-Authentik-Groups', '').split('|')]
        return {
            'uid': self.headers.get('X-Authentik-UID', '').strip(),
            'email': email,
            'role': 'admin' if PROXY_ADMIN_GROUP in groups else 'user',
        }

    def current_user(self):
        if not getattr(self.server, 'auth_required', False):
            return self.store.user(self.store.default_user_id)
        identity = self.proxy_identity()
        if identity:
            try:
                return self.store.upsert_proxy_user(identity['uid'], identity['email'], identity['role'])
            except Exception as exc:
                self.log_error('proxy identity rejected: %r', exc)
                return None
        token = self.cookie_token()
        return self.store.auth_user(token_hash(token)) if token else None

    def require_user(self):
        user = self.current_user()
        if user is None:
            self.send_json({'error': 'Authentication required'}, 401)
        return user

    def require_admin(self):
        user = self.require_user()
        if user is not None and user['role'] != 'admin':
            self.send_json({'error': 'Admin role required'}, 403)
            return None
        return user

    def session_cookie(self, token=None):
        secure = (os.environ.get('COOKIE_SECURE', '0') == '1'
                  or self.headers.get('X-Forwarded-Proto', '').lower() == 'https')
        parts = [f'{SESSION_COOKIE}={token or ""}', 'Path=/', 'HttpOnly', 'SameSite=Strict']
        parts.append(f'Max-Age={SESSION_TTL}' if token else 'Max-Age=0')
        if secure:
            parts.append('Secure')
        return '; '.join(parts)

    def enforce_request_policy(self, include_origin=False):
        rejected = request_policy(self.headers.get('Host'),
                                  self.headers.get('Origin') if include_origin else None,
                                  forwarded_host=self.headers.get('X-Forwarded-Host'))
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

    def send_json(self, data, status=200, extra=None):
        self.send_bytes(json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8',
                        status, extra)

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
                      'style.css': ('style.css', 'text/css'),
                      'InterVariable.woff2': ('InterVariable.woff2', 'font/woff2')}
            if len(parts) == 1 and parts[0] in static:
                filename, mime = static[parts[0]]
                return self.send_asset(filename, mime if mime == 'font/woff2' else mime + '; charset=utf-8')
            if parts[0] in {'chat', 'workshop', 'internals', 'logs', 'users'} and len(parts) <= 2:
                return self.send_asset('index.html', 'text/html; charset=utf-8')
            if parts == ['api', 'health']:
                return self.send_json({'status': 'ok', 'worker_alive': self.server.worker.thread.is_alive()})
            if parts == ['api', 'auth', 'me']:
                user = self.current_user()
                if user is None:
                    return self.send_json({'error': 'Authentication required'}, 401)
                return self.send_json({'user': public_user(user)})
            if parts[:1] == ['api']:
                user = self.require_user()
                if user is None:
                    return
                user_id = user['id']
            if parts == ['api', 'model']:
                return self.send_json(model_payload(self.store, user_id=user_id))
            if parts == ['api', 'state']:
                base = user_workspace(user_id) if getattr(self.server, 'auth_required', False) else WORKSPACE
                directories = ['.']
                pending = [base]
                while pending and len(directories) < 200:
                    try:
                        with os.scandir(pending.pop(0)) as scan:
                            entries = sorted(scan, key=lambda item: item.name)
                    except OSError:  # e.g. a directory made unreadable with the chmod tool
                        continue
                    for entry in entries:
                        if entry.is_dir(follow_symlinks=False) and len(directories) < 200:
                            directories.append(str(Path(entry.path).relative_to(base)))
                            pending.append(entry.path)
                return self.send_json(dict(profiles=self.store.profiles(user_id), sessions=self.store.sessions(user_id),
                                           queue=self.store.queue(user_id), catalog=CATALOG, directories=directories,
                                           user=public_user(user), timezone=TIMEZONE))
            if parts == ['api', 'users']:
                if user['role'] != 'admin':
                    return self.send_json({'error': 'Admin role required'}, 403)
                return self.send_json({'users': self.store.users()})
            if parts == ['api', 'jobs']:
                limit, before = pagination(self.path)
                jobs, has_more = self.store.jobs_page(limit, before, user_id)
                return self.send_json(dict(jobs=jobs, has_more=has_more, summary=self.store.log_summary(user_id)))
            if len(parts) == 3 and parts[:2] == ['api', 'sessions']:
                limit, before = pagination(self.path)
                session = self.store.session(parts[2], user_id)
                jobs, has_more = self.store.session_page(parts[2], limit, before, user_id)
                return self.send_json(dict(session=session, jobs=jobs, has_more=has_more))
            if len(parts) == 4 and parts[:2] == ['api', 'jobs'] and parts[3] == 'stream':
                return self.stream(int(parts[2]), user_id)
            if len(parts) == 4 and parts[:2] == ['api', 'jobs'] and parts[3] == 'audit':
                self.store.job(int(parts[2]), user_id)
                return self.send_json(self.store.verify_events(int(parts[2]), user_id))
            self.send_json({'error': 'Not found'}, 404)
        except KeyError:
            self.send_json({'error': 'Not found'}, 404)
        except ValueError as exc:
            self.send_json({'error': str(exc)}, 400)
        except Exception as exc:
            self.internal_error('GET', exc)

    def stream(self, jid, user_id):
        if not self.server.stream_slots.acquire(blocking=False):
            return self.send_json({'error': 'Too many event streams'}, 503)
        try:
            return self._stream(jid, user_id)
        finally:
            self.server.stream_slots.release()

    def _stream(self, jid, user_id):
        self.store.job(jid, user_id)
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
                events = self.store.events(jid, after, user_id)
                for event in events:
                    payload = json.dumps(event, ensure_ascii=False)
                    self.wfile.write(f'id: {event["id"]}\ndata: {payload}\n\n'.encode())
                    after = event['id']
                if events:
                    self.wfile.flush()
                    if events[-1]['kind'] == 'done':
                        return
                if not events and self.store.job(jid, user_id)['status'] not in ['queued', 'running', 'waiting_approval']:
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
            parts = urlsplit(self.path).path.strip('/').split('/')
            length = int(self.headers.get('Content-Length', '0'))
            limit = 8_000_000 if parts == ['api', 'database', 'import'] else 128000
            if not 0 < length <= limit:
                raise ValueError('Invalid request size')
            raw = self.rfile.read(length)
            if len(raw) != length:
                raise ValueError('Incomplete request body')
            body = json.loads(raw)
            if not isinstance(body, dict):
                raise ValueError('Expected a JSON object')
            if parts == ['api', 'auth', 'login']:
                username, password = body.get('username'), body.get('password')
                if not isinstance(username, str) or not isinstance(password, str):
                    raise ValueError('Username and password are required')
                client = self.client_address[0]
                if LOGIN_THROTTLE.blocked(client, username):
                    return self.send_json({'error': 'Too many failed logins; try again later'}, 429)
                row = self.store.user_by_username(username)
                if row is None or not verify_password(row['password_hash'], password):
                    LOGIN_THROTTLE.failed(client, username)
                    return self.send_json({'error': 'Invalid username or password'}, 401)
                LOGIN_THROTTLE.passed(client, username)
                user = {key: row[key] for key in ('id', 'username', 'role', 'created')}
                user_workspace(user['id'])
                token = new_token()
                self.store.create_auth_session(user['id'], token_hash(token), time.time() + SESSION_TTL)
                return self.send_json({'user': public_user(user)}, extra={'Set-Cookie': self.session_cookie(token)})
            if parts == ['api', 'auth', 'logout']:
                token = self.cookie_token()
                if token:
                    self.store.delete_auth_session(token_hash(token))
                payload = {'ok': True}
                if self.proxy_identity():
                    payload['logout_url'] = '/outpost.goauthentik.io/sign_out'
                return self.send_json(payload, extra={'Set-Cookie': self.session_cookie()})
            if parts == ['api', 'users']:
                user = self.require_admin()
                if user is None:
                    return
                created = self.store.create_user(body.get('username'), body.get('password'), body.get('role', 'user'))
                user_workspace(created['id'])
                return self.send_json(created, 201)
            if len(parts) == 3 and parts[:2] == ['api', 'users']:
                user = self.require_admin()
                if user is None:
                    return
                updated = self.store.update_user(parts[2], body.get('username'), body.get('password'),
                                                 body.get('role'), actor_id=user['id'])
                return self.send_json(updated)
            if parts[:1] != ['api']:
                return self.send_json({'error': 'Not found'}, 404)
            user = self.require_user()
            if user is None:
                return
            user_id = user['id']
            workspace = user_workspace(user_id) if getattr(self.server, 'auth_required', False) else WORKSPACE
            if parts == ['api', 'profiles']:
                config = validate_config(body['config'], workspace)
                return self.send_json(self.store.save_profile(config, body.get('id'), user_id))
            if parts == ['api', 'model', 'test']:
                connection, _, _, effective_key = model_form(self.store, body, user_id)
                return self.send_json(model_payload(self.store, connection, effective_key, user_id))
            if parts == ['api', 'model']:
                connection, api_key, clear, _ = model_form(self.store, body, user_id)
                saved = self.store.save_model_connection(connection, api_key, clear, user_id)
                return self.send_json(model_payload(self.store, saved, user_id=user_id))
            if parts == ['api', 'sessions']:
                return self.send_json(self.store.create_session(body['mode'], body['profile_id'], body.get('title'),
                                                                   body.get('kind', ''), body.get('brief'), user_id), 201)
            if parts == ['api', 'database', 'import']:
                bundle = body.get('bundle')
                if not isinstance(bundle, dict):
                    raise ValueError('Database bundle is required')
                files = bundle.get('workspace') or {}
                if not isinstance(files, dict) or len(files) > 1000:
                    raise ValueError('Invalid workspace file list')
                base = workspace.resolve()
                total = 0
                pending = []
                for name, content in files.items():
                    if not isinstance(name, str) or not isinstance(content, str):
                        raise ValueError('Invalid workspace file')
                    relative = Path(name)
                    if not name or relative.is_absolute() or '..' in relative.parts:
                        raise ValueError('Invalid workspace path')
                    target = (base / relative).resolve()
                    if target != base and base not in target.parents:
                        raise ValueError('Invalid workspace path')
                    encoded = content.encode('utf-8')
                    total += len(encoded)
                    if len(encoded) > 1_000_000 or total > 10_000_000:
                        raise ValueError('Database workspace is too large')
                    pending.append((target, content))
                for target, content in pending:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_text(content, encoding='utf-8')
                bundle = dict(bundle)
                bundle.pop('workspace', None)
                return self.send_json(self.store.import_demo(user_id, bundle, workspace))
            if len(parts) == 4 and parts[:2] == ['api', 'sessions'] and parts[3] == 'outcome':
                self.store.set_outcome(parts[2], body['kind'], body['actual'], body.get('brief'), user_id)
                return self.send_json({'ok': True})
            if len(parts) == 4 and parts[:2] == ['api', 'sessions'] and parts[3] == 'messages':
                return self.send_json(self.store.submit(parts[2], body['content'], user_id), 202)
            if len(parts) == 4 and parts[:2] == ['api', 'jobs'] and parts[3] == 'cancel':
                self.store.cancel(int(parts[2]), user_id)
                return self.send_json({'ok': True})
            if len(parts) == 3 and parts[:2] == ['api', 'approvals']:
                result = self.store.resolve_approval(int(parts[2]), body['decision'], user_id)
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
            if parts[:1] == ['api']:
                user = self.require_user()
                if user is None:
                    return
                user_id = user['id']
            if parts == ['api', 'sessions']:
                count = self.store.delete_all_sessions(user_id)
                return self.send_json({'ok': True, 'deleted': count})
            if parts == ['api', 'profiles']:
                return self.send_json({'ok': True, **self.store.delete_all_profiles(user_id)})
            if len(parts) == 3 and parts[:2] == ['api', 'sessions']:
                self.store.delete_session(parts[2], user_id)
            elif len(parts) == 3 and parts[:2] == ['api', 'profiles']:
                self.store.delete_profile(parts[2], user_id)
            elif len(parts) == 3 and parts[:2] == ['api', 'users']:
                if user['role'] != 'admin':
                    return self.send_json({'error': 'Admin role required'}, 403)
                removed = self.store.delete_user(parts[2], actor_id=user['id'])
                shutil.rmtree(USERS_WORKSPACE / removed['id'], ignore_errors=True)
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
    worker = Worker(store, WORKSPACE, ENDPOINT, per_user=True)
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
