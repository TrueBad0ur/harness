"""Shared, unauthenticated LAN UI for the harness. No third-party Python packages."""
import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .agent import CATALOG
from .engine import Worker, validate_config
from .store import Store

ROOT = Path(__file__).resolve().parent
WORKSPACE = Path(os.environ.get('WORKSPACE', ROOT / 'workspace')).resolve()
DATA = Path(os.environ.get('DATA_DIR', ROOT / 'data'))
ENDPOINT = os.environ.get('MODEL_ENDPOINT', 'http://127.0.0.1:18080/v1')
MODEL_NAME = os.environ.get('MODEL_NAME', 'Local model')
ALLOWED_HOSTS = {host.strip().lower() for host in
                 os.environ.get('ALLOWED_HOSTS', '*').split(',') if host.strip()}


def request_policy(host, origin=None, allowed_hosts=None):
    allowed = ALLOWED_HOSTS if allowed_hosts is None else allowed_hosts
    try:
        parsed_host = urlsplit('//' + (host or ''))
        hostname = (parsed_host.hostname or '').lower().rstrip('.')
        if not hostname or ('*' not in allowed and hostname not in allowed):
            return 421, 'The requested host is not configured for this service'
        if origin:
            parsed_origin = urlsplit(origin)
            if parsed_origin.scheme not in {'http', 'https'} or parsed_origin.netloc.lower() != host.lower():
                return 403, 'The request must originate from this site'
    except ValueError:
        return 421, 'Invalid request host'
    return None


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32

    def __init__(self, address, handler):
        self.request_slots = threading.BoundedSemaphore(64)
        self.stream_slots = threading.BoundedSemaphore(16)
        super().__init__(address, handler)

    def process_request(self, request, client_address):
        if not self.request_slots.acquire(blocking=False):
            try:
                request.sendall(b'HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 0\r\n\r\n')
            finally:
                request.close()
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.request_slots.release()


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

    def send_json(self, data, status=200):
        self.send_bytes(json.dumps(data, ensure_ascii=False).encode(), 'application/json; charset=utf-8', status)

    def send_bytes(self, body, content_type, status=200):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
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
                return self.send_bytes((ROOT / 'web' / filename).read_bytes(), mime + '; charset=utf-8')
            if parts[0] in {'chat', 'workshop', 'internals', 'logs'} and len(parts) <= 2:
                return self.send_bytes((ROOT / 'web' / 'index.html').read_bytes(), 'text/html; charset=utf-8')
            if parts == ['api', 'health']:
                return self.send_json({'status': 'ok', 'worker_alive': self.server.worker.thread.is_alive()})
            if parts == ['api', 'model']:
                try:
                    with urllib.request.urlopen(ENDPOINT.removesuffix('/v1') + '/health', timeout=2) as response:
                        ready = response.status == 200
                except OSError:
                    ready = False
                return self.send_json({'ready': ready, 'name': MODEL_NAME, 'slots': 1})
            if parts == ['api', 'state']:
                directories = ['.']
                for index, path in enumerate(WORKSPACE.rglob('*')):
                    if index >= 200:
                        break
                    if path.is_dir() and path.resolve().is_relative_to(WORKSPACE):
                        directories.append(str(path.relative_to(WORKSPACE)))
                return self.send_json(dict(profiles=self.store.profiles(), sessions=self.store.sessions(),
                                           queue=self.store.queue(), catalog=CATALOG, directories=directories))
            if len(parts) == 3 and parts[:2] == ['api', 'sessions']:
                session = self.store.session(parts[2])
                return self.send_json(dict(session=session, jobs=self.store.session_jobs(parts[2])))
            if len(parts) == 4 and parts[:2] == ['api', 'jobs'] and parts[3] == 'stream':
                return self.stream(int(parts[2]))
            self.send_json({'error': 'Not found'}, 404)
        except KeyError:
            self.send_json({'error': 'Not found'}, 404)
        except ValueError as exc:
            self.send_json({'error': str(exc)}, 400)
        except (OSError, TypeError) as exc:
            self.log_error('GET failed: %s', exc)
            self.send_json({'error': 'The request could not be completed'}, 500)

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
                if self.store.job(jid)['status'] not in ['queued', 'running', 'waiting_approval'] and not events:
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
            if parts == ['api', 'sessions']:
                return self.send_json(self.store.create_session(body['mode'], body['profile_id']), 201)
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
        except OSError as exc:
            self.log_error('POST failed: %s', exc)
            self.send_json({'error': 'The request could not be completed'}, 500)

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
        except OSError as exc:
            self.log_error('DELETE failed: %s', exc)
            self.send_json({'error': 'The request could not be completed'}, 500)


if __name__ == '__main__':
    WORKSPACE.mkdir(parents=True, exist_ok=True)
    DATA.mkdir(parents=True, exist_ok=True)
    DATA.chmod(0o700)
    store = Store(DATA / 'harness.sqlite3')
    worker = Worker(store, WORKSPACE, ENDPOINT)
    http = BoundedThreadingHTTPServer(('0.0.0.0', 18081), Handler)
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
