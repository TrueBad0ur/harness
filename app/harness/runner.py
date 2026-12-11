"""Isolated script runner: executes one workspace script without the harness database.

The service mounts only the workspace, has no route to the model or MCP networks and
requires the shared token from RUNNER_TOKEN. The web container never executes workspace
scripts itself, so a script cannot read /data/harness.sqlite3.
"""
import hmac
import json
import os
import re
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from .httpcommon import BoundedThreadingHTTPServer
from .script_runner import SCRIPT_TIMEOUT, execute_script

WORKSPACE = Path(os.environ.get('WORKSPACE', '/workspace')).resolve()
TOKEN = os.environ.get('RUNNER_TOKEN', '')
PORT = int(os.environ.get('RUNNER_PORT', '8080'))
USER_PATH = re.compile(r'[0-9a-f]{12,32}')
MAX_BODY = 128 * 1024
MAX_SCRIPT = 1024 * 1024


class Server(BoundedThreadingHTTPServer):
    max_requests = 16


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def setup(self):
        super().setup()
        self.connection.settimeout(30)

    def send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == '/health':
            return self.send_json({'status': 'ok'})
        self.send_json({'error': 'Not found'}, 404)

    def do_POST(self):
        if self.path != '/run':
            return self.send_json({'error': 'Not found'}, 404)
        if not TOKEN or not hmac.compare_digest(self.headers.get('X-Runner-Token', ''), TOKEN):
            return self.send_json({'error': 'Unauthorized'}, 401)
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= MAX_BODY:
                raise ValueError('Invalid request size')
            body = json.loads(self.rfile.read(length))
            if not isinstance(body, dict) or set(body) != {'user', 'scope', 'path', 'arguments'}:
                raise ValueError('Expected user, scope, path and arguments')
            user, scope, path, arguments = (body['user'], body['scope'], body['path'], body['arguments'])
            if not all(isinstance(item, str) for item in (user, scope, path, arguments)):
                raise ValueError('All fields must be strings')
            if not USER_PATH.fullmatch(user) or len(scope) > 256 or len(path) > 256 or len(arguments) > 12000:
                raise ValueError('Invalid script request')
            users = WORKSPACE / 'users'
            root = (users / user).resolve()
            base = (root / scope).resolve()
            target = (base / path).resolve()
            if not root.is_relative_to(users) or not base.is_relative_to(root) or not target.is_relative_to(base):
                raise ValueError('Path escapes the workspace')
            if not target.is_file():
                raise ValueError('Script path must be a regular file')
            if target.stat().st_size > MAX_SCRIPT:
                raise ValueError('Scripts are limited to 1 MiB')
            return self.send_json(execute_script(target, base, arguments, SCRIPT_TIMEOUT))
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            return self.send_json({'error': str(exc)}, 400)
        except Exception:
            return self.send_json({'error': 'The script could not be executed'}, 500)

    def log_message(self, *_args):
        pass


if __name__ == '__main__':
    if not TOKEN:
        raise SystemExit('RUNNER_TOKEN is required')
    print(f'Script runner listening on :{PORT}', flush=True)
    Server(('0.0.0.0', PORT), Handler).serve_forever()
