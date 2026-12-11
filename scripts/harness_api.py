"""Small JSON client shared by the harness maintenance scripts."""
import http.cookiejar
import json
import os
import time
import urllib.error
import urllib.request


class Api:
    def __init__(self, base, *, timeout=30, retries=0, retry_delay=0, retry_status=(), fatal=False,
                 username=None, password=None):
        self.base = base.rstrip('/')
        self.timeout = timeout
        self.retries = retries
        self.retry_delay = retry_delay
        self.retry_status = frozenset(retry_status)
        self.fatal = fatal
        self.username = username if username is not None else os.environ.get('HARNESS_USERNAME')
        self.password = password if password is not None else os.environ.get('HARNESS_PASSWORD')
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.logged_in = False

    def login(self):
        if self.logged_in or not self.username:
            return
        body = json.dumps({'username': self.username, 'password': self.password or ''}).encode()
        prefix = self.base if self.base.endswith('/api') else self.base + '/api'
        request = urllib.request.Request(f'{prefix}/auth/login', data=body, method='POST',
                                         headers={'Content-Type': 'application/json'})
        with self.opener.open(request, timeout=self.timeout) as response:
            json.load(response)
        self.logged_in = True

    def call(self, method, path, body=None):
        self.login()
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(
            f'{self.base}/{path.lstrip("/")}', data=data, method=method,
            headers={'Content-Type': 'application/json'},
        )
        last_error = None
        for attempt in range(self.retries + 1):
            try:
                with self.opener.open(request, timeout=self.timeout) as response:
                    return json.load(response)
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code not in self.retry_status or attempt == self.retries:
                    if self.fatal:
                        message = exc.read(500).decode(errors='replace')
                        raise SystemExit(f'{method} {path}: HTTP {exc.code} {message}') from exc
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
                last_error = exc
                if attempt == self.retries:
                    if self.fatal:
                        raise SystemExit(f'{method} {path}: server unreachable') from exc
                    raise
            time.sleep(self.retry_delay)
        raise last_error  # pragma: no cover

    def get(self, path):
        return self.call('GET', path)
