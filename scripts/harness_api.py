"""Small JSON client shared by the harness maintenance scripts."""
import json
import time
import urllib.error
import urllib.request


class Api:
    def __init__(self, base, *, timeout=30, retries=0, retry_delay=0, retry_status=(), fatal=False):
        self.base = base.rstrip('/')
        self.timeout = timeout
        self.retries = retries
        self.retry_delay = retry_delay
        self.retry_status = frozenset(retry_status)
        self.fatal = fatal

    def call(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(
            f'{self.base}/{path.lstrip("/")}', data=data, method=method,
            headers={'Content-Type': 'application/json'},
        )
        last_error = None
        for attempt in range(self.retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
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
