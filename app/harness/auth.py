"""Password hashing, session tokens and login throttle for the multi-user harness."""
import base64
import hashlib
import hmac
import secrets
import threading
import time

SCRYPT_N = 2 ** 14
SCRYPT_R = 8
SCRYPT_P = 1
SCRYPT_DKLEN = 32
USERNAME = r'[A-Za-z0-9_.-]{1,32}'
PASSWORD_MAX = 200


def hash_password(password):
    if not isinstance(password, str) or not 1 <= len(password) <= PASSWORD_MAX:
        raise ValueError(f'Password must contain 1-{PASSWORD_MAX} characters')
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode('utf-8'), salt=salt, n=SCRYPT_N, r=SCRYPT_R, p=SCRYPT_P,
                            dklen=SCRYPT_DKLEN)
    return 'scrypt${}${}${}${}${}'.format(
        SCRYPT_N, SCRYPT_R, SCRYPT_P,
        base64.urlsafe_b64encode(salt).decode(), base64.urlsafe_b64encode(digest).decode())


def verify_password(stored, password):
    if not isinstance(stored, str) or not isinstance(password, str):
        return False
    try:
        scheme, n, r, p, salt, digest = stored.split('$')
        if scheme != 'scrypt':
            return False
        expected = base64.urlsafe_b64decode(digest.encode())
        actual = hashlib.scrypt(password.encode('utf-8'), salt=base64.urlsafe_b64decode(salt.encode()),
                                n=int(n), r=int(r), p=int(p), dklen=len(expected))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(actual, expected)


def token_hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def new_token():
    return secrets.token_urlsafe(32)


class LoginThrottle:
    """Bound failed logins per client and username; successful login clears the pair."""

    def __init__(self, limit=10, window=300, max_entries=1024):
        self.limit, self.window, self.max_entries = limit, window, max_entries
        self.lock = threading.Lock()
        self.attempts = {}

    def _key(self, client, username):
        return (client or '', (username or '').lower())

    def blocked(self, client, username):
        now = time.monotonic()
        key = self._key(client, username)
        with self.lock:
            for item, (count, started) in list(self.attempts.items()):
                if now - started > self.window:
                    del self.attempts[item]
            count, started = self.attempts.get(key, (0, now))
            return count >= self.limit

    def failed(self, client, username):
        now = time.monotonic()
        key = self._key(client, username)
        with self.lock:
            count, started = self.attempts.get(key, (0, now))
            if key not in self.attempts and len(self.attempts) >= self.max_entries:
                oldest = min(self.attempts, key=lambda item: self.attempts[item][1])
                self.attempts.pop(oldest, None)
            self.attempts[key] = (count + 1, started)

    def passed(self, client, username):
        with self.lock:
            self.attempts.pop(self._key(client, username), None)
