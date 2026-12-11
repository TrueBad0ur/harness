"""Fixed-upstream loopback proxy for direct access to the isolated model API."""
import http.client
import os
from http.server import BaseHTTPRequestHandler

from .httpcommon import BoundedThreadingHTTPServer, allowed_hosts_from_env, host_allowed


UPSTREAM_HOST = os.environ.get('UPSTREAM_HOST', 'model')
UPSTREAM_PORT = int(os.environ.get('UPSTREAM_PORT', '8080'))
MAX_BODY = 2 * 1024 * 1024
ALLOWED_HOSTS = allowed_hosts_from_env()


class Server(BoundedThreadingHTTPServer):
    request_queue_size = 16
    max_requests = 16


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def setup(self):
        super().setup()
        self.connection.settimeout(120)

    def proxy(self):
        upstream = None
        headers_sent = False
        try:
            if not host_allowed(self.headers.get('Host'), ALLOWED_HOSTS):
                return self.send_error(421)
            length = int(self.headers.get('Content-Length', '0'))
            if length < 0 or length > MAX_BODY:
                return self.send_error(413)
            body = self.rfile.read(length) if length else None
            if body is not None and len(body) != length:
                return self.send_error(400)
            headers = {'Host': f'{UPSTREAM_HOST}:{UPSTREAM_PORT}'}
            for name in ['Content-Type', 'Authorization', 'X-API-Key']:
                if self.headers.get(name):
                    headers[name] = self.headers[name]
            upstream = http.client.HTTPConnection(UPSTREAM_HOST, UPSTREAM_PORT, timeout=120)
            upstream.request(self.command, self.path, body=body, headers=headers)
            response = upstream.getresponse()
            self.send_response(response.status)
            content_type = response.getheader('Content-Type')
            if content_type:
                self.send_header('Content-Type', content_type)
            self.send_header('Cache-Control', 'no-store')
            self.send_header('Connection', 'close')
            self.end_headers()
            headers_sent = True
            while chunk := response.read(65536):
                self.wfile.write(chunk)
                self.wfile.flush()
            self.close_connection = True
        except (OSError, ValueError, http.client.HTTPException):
            self.close_connection = True
            if not headers_sent:
                self.send_error(502)
        finally:
            if upstream is not None:
                upstream.close()

    do_GET = proxy
    do_POST = proxy

    def log_message(self, *_args):
        pass


if __name__ == '__main__':
    print('Model loopback proxy listening on :8080', flush=True)
    Server(('0.0.0.0', 8080), Handler).serve_forever()
