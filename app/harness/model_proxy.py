"""Fixed-upstream loopback proxy for direct access to the isolated model API."""
import http.client
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


UPSTREAM_HOST = os.environ.get('UPSTREAM_HOST', 'model')
UPSTREAM_PORT = int(os.environ.get('UPSTREAM_PORT', '8080'))
MAX_BODY = 2 * 1024 * 1024


class Server(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 16

    def __init__(self, address, handler):
        self.slots = threading.BoundedSemaphore(16)
        super().__init__(address, handler)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            request.close()
            return
        super().process_request(request, client_address)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def setup(self):
        super().setup()
        self.connection.settimeout(120)

    def proxy(self):
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if length < 0 or length > MAX_BODY:
                return self.send_error(413)
            body = self.rfile.read(length) if length else None
            if body is not None and len(body) != length:
                return self.send_error(400)
            headers = {'Host': f'{UPSTREAM_HOST}:{UPSTREAM_PORT}'}
            if self.headers.get('Content-Type'):
                headers['Content-Type'] = self.headers['Content-Type']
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
            while chunk := response.read(65536):
                self.wfile.write(chunk)
                self.wfile.flush()
            self.close_connection = True
            upstream.close()
        except (OSError, ValueError, http.client.HTTPException):
            if not self.wfile.closed:
                self.send_error(502)

    do_GET = proxy
    do_POST = proxy

    def log_message(self, *_args):
        pass


if __name__ == '__main__':
    print('Model loopback proxy listening on :8080', flush=True)
    Server(('0.0.0.0', 8080), Handler).serve_forever()
