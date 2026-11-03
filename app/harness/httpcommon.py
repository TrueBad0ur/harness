"""Host allowlist and bounded threading server shared by the web UI and the model proxy."""
import os
import threading
from http.server import ThreadingHTTPServer
from urllib.parse import urlsplit


def allowed_hosts_from_env():
    return {host.strip().lower() for host in os.environ.get('ALLOWED_HOSTS', '*').split(',') if host.strip()}


def host_allowed(host, allowed):
    try:
        hostname = (urlsplit('//' + (host or '')).hostname or '').lower().rstrip('.')
    except ValueError:
        return False
    return bool(hostname) and ('*' in allowed or hostname in allowed)


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32
    max_requests = 64

    def __init__(self, address, handler):
        self.request_slots = threading.BoundedSemaphore(self.max_requests)
        super().__init__(address, handler)

    @staticmethod
    def reject_busy(request):
        try:
            request.sendall(b'HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\nContent-Length: 0\r\n\r\n')
        finally:
            request.close()

    def process_request(self, request, client_address):
        if not self.request_slots.acquire(blocking=False):
            self.reject_busy(request)
            return
        try:
            super().process_request(request, client_address)
        except RuntimeError:  # the container PID limit refused a new thread; do not leak the slot
            self.request_slots.release()
            self.reject_busy(request)

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.request_slots.release()
