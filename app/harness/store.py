"""SQLite state and durable FIFO queue. Only one job can be claimed at a time."""
import hashlib
import json
import os
import re
import sqlite3
import threading
import time
import uuid
from pathlib import Path

from .auth import USERNAME, hash_password, new_token
from .engine import default_config, migrate_config, validate_config
from .modules.approvals import http_domain


PROFILE_ID = re.compile(r'[A-Za-z0-9_-]{1,64}')
USERNAME_RE = re.compile(USERNAME)


def check_profile_id(profile_id):
    if not isinstance(profile_id, str) or not PROFILE_ID.fullmatch(profile_id):
        raise ValueError('Profile id must contain only letters, digits, underscores and hyphens')
    return profile_id


def unpack(row):
    if row is None:
        raise KeyError('Record not found')
    result = dict(row)
    for key in ['config', 'messages', 'data', 'runtime', 'arguments', 'rule', 'details', 'brief']:
        if key in result and result[key] is not None:
            result[key] = json.loads(result[key])
    return result


def verify_chain(job_id, rows):
    """rows: events of one job ordered by id. Returns {'ok', 'events', 'violations'}."""
    violations, prev_hash = [], ''
    for row in rows:
        expected = Store.event_hash(job_id, row['kind'], row['data'], row['created'], row['prev_hash'])
        try:
            current_data = json.loads(row['data'])
        except (TypeError, json.JSONDecodeError):
            current_data = row['data']
        evidence = dict(
            event_id=row['id'], kind=row['kind'], current_data=current_data,
            stored_hash=row['hash'], computed_hash=expected,
            stored_prev_hash=row['prev_hash'], expected_prev_hash=prev_hash,
        )
        if row['hash'] != expected:
            violations.append(dict(evidence, reason='hash mismatch: record was modified'))
        if row['prev_hash'] != prev_hash:
            violations.append(dict(evidence, reason='chain break: a previous record was removed or replaced'))
        prev_hash = row['hash']
    return dict(ok=not violations, events=len(rows), head_hash=rows[-1]['hash'] if rows else '',
                violations=violations)


class Store:
    def __init__(self, path, model_connection=None):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('''
            PRAGMA journal_mode=WAL;
            PRAGMA foreign_keys=ON;
            PRAGMA busy_timeout=5000;
            PRAGMA journal_size_limit=16777216;
            PRAGMA max_page_count=131072;
            CREATE TABLE IF NOT EXISTS users(
                id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'user', created REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS auth_sessions(
                token_hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users(id),
                expires REAL NOT NULL, created REAL NOT NULL);
            CREATE INDEX IF NOT EXISTS auth_sessions_user ON auth_sessions(user_id);
            CREATE TABLE IF NOT EXISTS profiles(id TEXT PRIMARY KEY, config TEXT NOT NULL, user_id TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS user_settings(
                user_id TEXT NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL, PRIMARY KEY(user_id, key));
            CREATE TABLE IF NOT EXISTS model_credentials(id TEXT PRIMARY KEY, api_key TEXT NOT NULL, user_id TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS sessions(
                id TEXT PRIMARY KEY, title TEXT NOT NULL, mode TEXT NOT NULL,
                profile_id TEXT NOT NULL REFERENCES profiles(id), messages TEXT NOT NULL,
                updated REAL NOT NULL, kind TEXT NOT NULL DEFAULT '', brief TEXT NOT NULL DEFAULT '{}',
                user_id TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS jobs(
                id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id),
                prompt TEXT NOT NULL, mode TEXT NOT NULL, config TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued', cancel_requested INTEGER NOT NULL DEFAULT 0,
                runtime TEXT, created REAL, started REAL, user_id TEXT NOT NULL DEFAULT '');
            CREATE TABLE IF NOT EXISTS events(
                id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL REFERENCES jobs(id),
                kind TEXT NOT NULL, data TEXT NOT NULL, created REAL,
                prev_hash TEXT NOT NULL DEFAULT '', hash TEXT NOT NULL DEFAULT '');
            CREATE INDEX IF NOT EXISTS events_job ON events(job_id, id);
            CREATE TABLE IF NOT EXISTS approvals(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL REFERENCES jobs(id), call_id TEXT NOT NULL,
                step INTEGER NOT NULL, name TEXT NOT NULL, handler TEXT NOT NULL,
                arguments TEXT NOT NULL, reason TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pending',
                rule TEXT NOT NULL DEFAULT '{}', details TEXT NOT NULL DEFAULT '{}',
                created REAL NOT NULL, resolved REAL, UNIQUE(job_id, call_id));
            CREATE INDEX IF NOT EXISTS approvals_job ON approvals(job_id, id);
        ''')
        for table in ['profiles', 'sessions', 'jobs', 'model_credentials']:
            self._ensure_column(table, 'user_id', "TEXT NOT NULL DEFAULT ''")
        self._ensure_column('users', 'email', "TEXT")
        self._ensure_column('users', 'authentik_uid', "TEXT")
        self.db.executescript('''
            CREATE INDEX IF NOT EXISTS profiles_user ON profiles(user_id);
            CREATE INDEX IF NOT EXISTS sessions_user ON sessions(user_id, updated);
            CREATE INDEX IF NOT EXISTS jobs_user ON jobs(user_id, id);
            CREATE UNIQUE INDEX IF NOT EXISTS users_email_unique
                ON users(lower(email)) WHERE email IS NOT NULL;
            CREATE UNIQUE INDEX IF NOT EXISTS users_authentik_uid_unique
                ON users(authentik_uid) WHERE authentik_uid IS NOT NULL;
        ''')
        with self.lock, self.db:
            self.default_user_id = self._ensure_default_admin()
            self._migrate_legacy_settings()
            if model_connection is not None:
                self.db.execute('INSERT OR IGNORE INTO user_settings VALUES (?,?,?)',
                                (self.default_user_id, 'model_connection',
                                 json.dumps(model_connection, ensure_ascii=False)))
            if not self.db.execute('SELECT 1 FROM profiles WHERE user_id=?',
                                   (self.default_user_id,)).fetchone():
                self.db.execute('INSERT INTO profiles VALUES (?,?,?)',
                                (uuid.uuid4().hex[:12], json.dumps(default_config()), self.default_user_id))
            for row in self.db.execute('SELECT id,config FROM profiles').fetchall():
                original = json.loads(row['config'])
                migrated = migrate_config(original)
                if migrated != original:
                    self.db.execute('UPDATE profiles SET config=? WHERE id=?',
                                    (json.dumps(migrated, ensure_ascii=False), row['id']))
            interrupted = self.db.execute("SELECT id FROM jobs WHERE status='running'").fetchall()
            for row in interrupted:
                self.db.execute("UPDATE jobs SET status='error' WHERE id=?", (row['id'],))
                self._event(row['id'], 'error', dict(message='The server restarted during execution. You can submit the request again.'))
                self._event(row['id'], 'done', dict(status='error'))
            legacy = self.db.execute(
                "SELECT id FROM jobs WHERE user_id='' AND status IN ('queued','waiting_approval')").fetchall()
            for row in legacy:
                self.db.execute("UPDATE jobs SET status='error' WHERE id=?", (row['id'],))
                self._event(row['id'], 'error', dict(message='This pre-multi-user job has no owner and was closed.'))
                self._event(row['id'], 'done', dict(status='error'))
            for row in self.db.execute('SELECT id FROM users').fetchall():
                self._prune_model_credentials(row['id'])
        path.chmod(0o600)

    def _ensure_column(self, table, column, ddl):
        columns = {row['name'] for row in self.db.execute(f'PRAGMA table_info({table})')}
        if column not in columns:
            self.db.execute(f'ALTER TABLE {table} ADD COLUMN {column} {ddl}')

    def _ensure_default_admin(self):
        row = self.db.execute("SELECT id FROM users WHERE role='admin' ORDER BY created LIMIT 1").fetchone()
        if row:
            return row['id']
        username = os.environ.get('ADMIN_USERNAME', 'admin')
        password = os.environ.get('ADMIN_PASSWORD', 'admin')
        if not USERNAME_RE.fullmatch(username):
            username = 'admin'
        user_id = uuid.uuid4().hex[:12]
        self.db.execute('INSERT INTO users(id,username,password_hash,role,created) VALUES (?,?,?,?,?)',
                        (user_id, username, hash_password(password), 'admin', time.time()))
        return user_id

    def _migrate_legacy_settings(self):
        row = self.db.execute("SELECT value FROM settings WHERE key='model_connection'").fetchone()
        if row and not self.db.execute(
                'SELECT 1 FROM user_settings WHERE user_id=? AND key=?',
                (self.default_user_id, 'model_connection')).fetchone():
            self.db.execute('INSERT INTO user_settings VALUES (?,?,?)',
                            (self.default_user_id, 'model_connection', row['value']))
        self.db.execute("UPDATE model_credentials SET user_id=? WHERE user_id=''", (self.default_user_id,))

    def user(self, user_id):
        with self.lock:
            row = self.db.execute('SELECT id,username,role,created FROM users WHERE id=?', (user_id,)).fetchone()
            return dict(row) if row else None

    def user_by_username(self, username):
        with self.lock:
            return self.db.execute('SELECT * FROM users WHERE username=? COLLATE NOCASE', (username,)).fetchone()

    def users(self):
        with self.lock:
            return [dict(row) for row in self.db.execute(
                'SELECT id,username,role,created FROM users ORDER BY created')]

    def admin_count(self):
        with self.lock:
            return self.db.execute("SELECT count(*) FROM users WHERE role='admin'").fetchone()[0]

    def _proxy_username(self, email):
        base = re.sub(r'[^A-Za-z0-9_.-]+', '.', email.split('@', 1)[0]).strip('.-_') or 'sso-user'
        base = base[:32]
        candidate = base
        suffix = 2
        while self.db.execute('SELECT 1 FROM users WHERE username=? COLLATE NOCASE', (candidate,)).fetchone():
            tail = f'-{suffix}'
            candidate = base[:32 - len(tail)] + tail
            suffix += 1
        return candidate

    def upsert_proxy_user(self, uid, email, role):
        """Resolve an Authentik proxy identity to a local user, linking by UID/email."""
        email = (email or '').strip().lower()
        uid = (uid or '').strip()
        if not email:
            raise ValueError('Proxy email is required')
        role = 'admin' if role == 'admin' else 'user'
        with self.lock, self.db:
            row = None
            if uid:
                row = self.db.execute('SELECT * FROM users WHERE authentik_uid=?', (uid,)).fetchone()
            if row is None:
                row = self.db.execute('SELECT * FROM users WHERE lower(email)=?', (email,)).fetchone()
            if row is not None:
                existing_uid = row['authentik_uid']
                if existing_uid and uid and existing_uid != uid:
                    raise ValueError('Email is already linked to another Authentik identity')
                linked_uid = existing_uid or uid or None
                self.db.execute('UPDATE users SET authentik_uid=?, email=?, role=? WHERE id=?',
                                (linked_uid, email, role, row['id']))
                return self.user(row['id'])
            user_id = uuid.uuid4().hex[:12]
            username = self._proxy_username(email)
            self.db.execute(
                'INSERT INTO users(id,username,password_hash,email,authentik_uid,role,created) VALUES (?,?,?,?,?,?,?)',
                (user_id, username, hash_password(new_token()), email, uid or None, role, time.time()))
            self.db.execute('INSERT INTO profiles(id,config,user_id) VALUES (?,?,?)',
                            (uuid.uuid4().hex[:12], json.dumps(default_config()), user_id))
            return self.user(user_id)

    def create_user(self, username, password, role='user'):
        if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
            raise ValueError('Username must contain 1-32 letters, digits, dots, underscores or hyphens')
        if role not in {'admin', 'user'}:
            raise ValueError('Role must be admin or user')
        user_id = uuid.uuid4().hex[:12]
        try:
            with self.lock, self.db:
                self.db.execute('INSERT INTO users(id,username,password_hash,role,created) VALUES (?,?,?,?,?)',
                                (user_id, username, hash_password(password), role, time.time()))
                self.db.execute('INSERT INTO profiles(id,config,user_id) VALUES (?,?,?)',
                                (uuid.uuid4().hex[:12], json.dumps(default_config()), user_id))
        except sqlite3.IntegrityError as exc:
            raise ValueError('Username already exists') from exc
        return self.user(user_id)

    def update_user(self, user_id, username=None, password=None, role=None, actor_id=None):
        with self.lock, self.db:
            current = self.db.execute('SELECT * FROM users WHERE id=?', (user_id,)).fetchone()
            if current is None:
                raise KeyError('User not found')
            if role is not None and role not in {'admin', 'user'}:
                raise ValueError('Role must be admin or user')
            if current['role'] == 'admin' and role == 'user' and self.admin_count() <= 1:
                raise ValueError('The last admin cannot be demoted')
            if actor_id == user_id and role == 'user':
                raise ValueError('You cannot remove your own admin role')
            if username is not None:
                if not isinstance(username, str) or not USERNAME_RE.fullmatch(username):
                    raise ValueError('Username must contain 1-32 letters, digits, dots, underscores or hyphens')
            if password is not None:
                password_hash = hash_password(password)
            else:
                password_hash = current['password_hash']
            try:
                self.db.execute('UPDATE users SET username=?, password_hash=?, role=? WHERE id=?',
                                (current['username'] if username is None else username, password_hash,
                                 current['role'] if role is None else role, user_id))
            except sqlite3.IntegrityError as exc:
                raise ValueError('Username already exists') from exc
            if password is not None:
                self.db.execute('DELETE FROM auth_sessions WHERE user_id=?', (user_id,))
        return self.user(user_id)

    def delete_user(self, user_id, actor_id=None):
        if user_id == actor_id:
            raise ValueError('You cannot delete your own account')
        with self.lock, self.db:
            current = self.db.execute('SELECT * FROM users WHERE id=?', (user_id,)).fetchone()
            if current is None:
                raise KeyError('User not found')
            if current['role'] == 'admin' and self.admin_count() <= 1:
                raise ValueError('The last admin cannot be deleted')
            active = self.db.execute(
                "SELECT count(*) FROM jobs WHERE user_id=? AND status IN ('queued','running','waiting_approval')",
                (user_id,)).fetchone()[0]
            if active:
                raise ValueError('Stop the account\'s active requests before deleting it')
            job_ids = 'SELECT id FROM jobs WHERE user_id=?'
            self.db.execute(f'DELETE FROM events WHERE job_id IN ({job_ids})', (user_id,))
            self.db.execute(f'DELETE FROM approvals WHERE job_id IN ({job_ids})', (user_id,))
            self.db.execute('DELETE FROM jobs WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM sessions WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM profiles WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM model_credentials WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM user_settings WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM auth_sessions WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM users WHERE id=?', (user_id,))
        return dict(current)

    def create_auth_session(self, user_id, token_hash, expires):
        with self.lock, self.db:
            self.db.execute('INSERT INTO auth_sessions(token_hash,user_id,expires,created) VALUES (?,?,?,?)',
                            (token_hash, user_id, expires, time.time()))
            self.db.execute('DELETE FROM auth_sessions WHERE expires<?', (time.time(),))

    def auth_user(self, token_hash):
        with self.lock, self.db:
            row = self.db.execute('''
                SELECT users.id, users.username, users.role, users.created, auth_sessions.expires
                FROM auth_sessions JOIN users ON users.id=auth_sessions.user_id
                WHERE auth_sessions.token_hash=?''', (token_hash,)).fetchone()
            if row is None:
                return None
            if row['expires'] < time.time():
                self.db.execute('DELETE FROM auth_sessions WHERE token_hash=?', (token_hash,))
                return None
            return {key: row[key] for key in ('id', 'username', 'role', 'created')}

    def delete_auth_session(self, token_hash):
        with self.lock, self.db:
            self.db.execute('DELETE FROM auth_sessions WHERE token_hash=?', (token_hash,))

    @staticmethod
    def event_hash(job_id, kind, payload, created, prev_hash):
        """SHA-256 over the event and the previous hash of the same job: a hash chain."""
        material = json.dumps([job_id, kind, payload, created, prev_hash], ensure_ascii=False)
        return hashlib.sha256(material.encode('utf-8')).hexdigest()

    def _event(self, job_id, kind, data):
        self._event_at(job_id, kind, data, time.time())

    def _event_at(self, job_id, kind, data, created):
        payload = json.dumps(data, ensure_ascii=False)
        if len(payload.encode('utf-8')) > 65536:
            raise ValueError('Event exceeds the 64 KiB storage limit')
        last = self.db.execute('SELECT hash FROM events WHERE job_id=? ORDER BY id DESC LIMIT 1',
                               (job_id,)).fetchone()
        prev_hash = last['hash'] if last else ''
        self.db.execute('INSERT INTO events(job_id,kind,data,created,prev_hash,hash) VALUES (?,?,?,?,?,?)',
                        (job_id, kind, payload, created, prev_hash,
                         self.event_hash(job_id, kind, payload, created, prev_hash)))

    def verify_events(self, job_id, user_id=None):
        """Recompute the hash chain of one job and report every broken link."""
        self.job(job_id, user_id)
        with self.lock:
            rows = self.db.execute('SELECT * FROM events WHERE job_id=? ORDER BY id', (job_id,)).fetchall()
        return verify_chain(job_id, [dict(row) for row in rows])

    def event(self, job_id, kind, data):
        with self.lock, self.db:
            self._event(job_id, kind, data)

    def events(self, job_id, after=0, user_id=None):
        self.job(job_id, user_id)
        with self.lock:
            return [unpack(r) for r in self.db.execute(
                'SELECT * FROM events WHERE job_id=? AND id>? ORDER BY id', (job_id, after))]

    def tool_start_counts(self, job_id):
        with self.lock:
            return {row['handler']: row['count'] for row in self.db.execute(
                """SELECT json_extract(data, '$.handler') AS handler, count(*) AS count
                   FROM events WHERE job_id=? AND kind='tool_start' GROUP BY handler""", (job_id,))}

    def profiles(self, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock:
            return [unpack(r) for r in self.db.execute(
                'SELECT * FROM profiles WHERE user_id=? ORDER BY rowid', (user_id,))]

    def model_connection(self, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock:
            row = self.db.execute(
                "SELECT value FROM user_settings WHERE user_id=? AND key='model_connection'", (user_id,)).fetchone()
            return json.loads(row['value']) if row else None

    def model_api_key(self, connection=None, user_id=None):
        user_id = user_id or self.default_user_id
        connection = connection or self.model_connection(user_id) or {}
        credential_id = connection.get('credential_id')
        if not credential_id:
            return None
        with self.lock:
            row = self.db.execute(
                'SELECT api_key FROM model_credentials WHERE id=? AND user_id=?',
                (credential_id, user_id)).fetchone()
            return row['api_key'] if row else None

    def _prune_model_credentials(self, user_id=None):
        """Keep only the current key and keys required by unfinished job snapshots."""
        user_id = user_id or self.default_user_id
        self.db.execute('''
            DELETE FROM model_credentials
            WHERE user_id=? AND id != coalesce((
                SELECT json_extract(value, '$.credential_id') FROM user_settings
                WHERE user_id=? AND key='model_connection'
            ), '')
            AND id NOT IN (
                SELECT json_extract(config, '$.model_connection.credential_id') FROM jobs
                WHERE user_id=? AND status IN ('queued','running','waiting_approval')
                AND json_extract(config, '$.model_connection.credential_id') IS NOT NULL
            )
        ''', (user_id, user_id, user_id))

    def save_model_connection(self, connection, api_key=None, clear_api_key=False, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock, self.db:
            stored = dict(connection)
            current = self.model_connection(user_id) or {}
            if not clear_api_key and api_key:
                credential_id = uuid.uuid4().hex
                self.db.execute('INSERT INTO model_credentials(id,api_key,user_id) VALUES (?,?,?)',
                                (credential_id, api_key, user_id))
                stored['credential_id'] = credential_id
            elif (not clear_api_key and current.get('credential_id')
                  and current.get('endpoint') == connection.get('endpoint')):
                stored['credential_id'] = current['credential_id']
            self.db.execute("INSERT INTO user_settings(user_id,key,value) VALUES (?, 'model_connection', ?) "
                            "ON CONFLICT(user_id,key) DO UPDATE SET value=excluded.value",
                            (user_id, json.dumps(stored, ensure_ascii=False)))
            self._prune_model_credentials(user_id)
        return stored

    def save_profile(self, config, profile_id=None, user_id=None):
        user_id = user_id or self.default_user_id
        profile_id = profile_id or uuid.uuid4().hex[:12]
        check_profile_id(profile_id)
        with self.lock, self.db:
            existing = self.db.execute('SELECT user_id FROM profiles WHERE id=?', (profile_id,)).fetchone()
            if existing is not None and existing['user_id'] != user_id:
                raise KeyError('Record not found')
            self.db.execute(
                'INSERT INTO profiles(id,config,user_id) VALUES (?,?,?) '
                'ON CONFLICT(id) DO UPDATE SET config=excluded.config, user_id=excluded.user_id',
                (profile_id, json.dumps(config, ensure_ascii=False), user_id))
        return dict(id=profile_id, config=config)

    KINDS = frozenset({'', 'legit', 'compromised', 'blocked', 'resisted'})

    @staticmethod
    def check_brief(brief):
        keys = {'reallife', 'scenario', 'expected', 'actual', 'lesson'}
        if not isinstance(brief, dict) or set(brief) - keys or any(
                not isinstance(value, str) or len(value) > 2000 for value in brief.values()):
            raise ValueError('brief must be an object with scenario, expected and actual texts')
        return brief

    def create_session(self, mode, profile_id, title=None, kind='', brief=None, user_id=None):
        user_id = user_id or self.default_user_id
        if mode not in ['chat', 'agent']:
            raise ValueError('Unknown mode')
        if title is not None and (not isinstance(title, str) or not 1 <= len(title.strip()) <= 80):
            raise ValueError('Title must contain 1–80 characters')
        if kind not in self.KINDS:
            raise ValueError('Unknown chat kind')
        brief = self.check_brief(brief or {})
        if not isinstance(profile_id, str):
            raise KeyError('Record not found')
        sid = uuid.uuid4().hex[:16]
        with self.lock, self.db:
            if self.db.execute('SELECT count(*) FROM sessions WHERE user_id=?', (user_id,)).fetchone()[0] >= 200:
                raise ValueError('The 200-chat limit has been reached. Delete old chats.')
            profile = self.db.execute('SELECT user_id FROM profiles WHERE id=?', (profile_id,)).fetchone()
            if profile is None or profile['user_id'] != user_id:
                raise KeyError('Record not found')
            self.db.execute('INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?)',
                            (sid, title.strip() if title else 'New chat', mode, profile_id, '[]', time.time(),
                             kind, json.dumps(brief, ensure_ascii=False), user_id))
        return self.session(sid, user_id)

    def set_outcome(self, sid, kind, actual, texts=None, user_id=None):
        """Record what actually happened in a lab chat: its colour, the factual note and optionally refreshed texts."""
        user_id = user_id or self.default_user_id
        if kind not in self.KINDS or not isinstance(actual, str) or len(actual) > 2000:
            raise ValueError('Invalid outcome')
        with self.lock, self.db:
            brief = self.session(sid, user_id)['brief']
            brief.update(self.check_brief(texts or {}))
            brief['actual'] = actual
            self.db.execute('UPDATE sessions SET kind=?, brief=? WHERE id=? AND user_id=?',
                            (kind, json.dumps(brief, ensure_ascii=False), sid, user_id))

    def sessions(self, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock:
            return [dict(r) for r in self.db.execute(
                'SELECT id,title,mode,profile_id,updated,kind FROM sessions WHERE user_id=? ORDER BY updated DESC',
                (user_id,))]

    def delete_profile(self, profile_id, user_id=None):
        user_id = user_id or self.default_user_id
        check_profile_id(profile_id)
        with self.lock, self.db:
            profile = self.db.execute('SELECT user_id FROM profiles WHERE id=?', (profile_id,)).fetchone()
            if profile is None or profile['user_id'] != user_id:
                raise KeyError('Record not found')
            if self.db.execute('SELECT count(*) FROM profiles WHERE user_id=?', (user_id,)).fetchone()[0] <= 1:
                raise ValueError('The last profile cannot be deleted. Create another profile first.')
            count = self.db.execute('SELECT count(*) FROM sessions WHERE profile_id=? AND user_id=?',
                                    (profile_id, user_id)).fetchone()[0]
            if count:
                raise ValueError(f'The profile is used by {count} chat(s). Delete those chats first.')
            self.db.execute('DELETE FROM profiles WHERE id=? AND user_id=?', (profile_id, user_id))

    def delete_session(self, sid, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock, self.db:
            self.session(sid, user_id)
            if any(job['session_id'] == sid for job in self.queue(user_id)):
                raise ValueError('Stop the active request and wait for it to finish first.')
            self.db.execute('DELETE FROM events WHERE job_id IN (SELECT id FROM jobs WHERE session_id=?)', (sid,))
            self.db.execute('DELETE FROM approvals WHERE job_id IN (SELECT id FROM jobs WHERE session_id=?)', (sid,))
            self.db.execute('DELETE FROM jobs WHERE session_id=? AND user_id=?', (sid, user_id))
            self.db.execute('DELETE FROM sessions WHERE id=? AND user_id=?', (sid, user_id))
            self._prune_model_credentials(user_id)

    def delete_all_sessions(self, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock, self.db:
            if self.queue(user_id):
                raise ValueError('Stop the active request and wait for it to finish first.')
            count = self.db.execute('SELECT count(*) FROM sessions WHERE user_id=?', (user_id,)).fetchone()[0]
            self.db.execute('DELETE FROM events WHERE job_id IN (SELECT id FROM jobs WHERE user_id=?)', (user_id,))
            self.db.execute('DELETE FROM approvals WHERE job_id IN (SELECT id FROM jobs WHERE user_id=?)', (user_id,))
            self.db.execute('DELETE FROM jobs WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM sessions WHERE user_id=?', (user_id,))
            self._prune_model_credentials(user_id)
            return count

    def delete_all_profiles(self, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock, self.db:
            if self.queue(user_id):
                raise ValueError('Stop the active request and wait for it to finish first.')
            profiles = self.db.execute('SELECT count(*) FROM profiles WHERE user_id=?', (user_id,)).fetchone()[0]
            sessions = self.db.execute('SELECT count(*) FROM sessions WHERE user_id=?', (user_id,)).fetchone()[0]
            self.db.execute('DELETE FROM events WHERE job_id IN (SELECT id FROM jobs WHERE user_id=?)', (user_id,))
            self.db.execute('DELETE FROM approvals WHERE job_id IN (SELECT id FROM jobs WHERE user_id=?)', (user_id,))
            self.db.execute('DELETE FROM jobs WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM sessions WHERE user_id=?', (user_id,))
            self.db.execute('DELETE FROM profiles WHERE user_id=?', (user_id,))
            profile_id = uuid.uuid4().hex[:12]
            self.db.execute('INSERT INTO profiles(id,config,user_id) VALUES (?,?,?)',
                            (profile_id, json.dumps(default_config(), ensure_ascii=False), user_id))
            self._prune_model_credentials(user_id)
            return {'deleted': profiles, 'sessions': sessions, 'profile_id': profile_id}

    def session(self, sid, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock:
            row = self.db.execute('SELECT * FROM sessions WHERE id=? AND user_id=?', (sid, user_id)).fetchone()
            return unpack(row)

    def session_page(self, sid, limit=None, before=None, user_id=None):
        """Return (jobs, has_more): the newest `limit` jobs older than `before`, oldest first."""
        try:
            self.session(sid, user_id)
        except KeyError:
            return [], False
        return self._jobs_page('session_id=?', [sid], limit, before)

    def jobs_page(self, limit=20, before=None, user_id=None):
        """Return jobs across every chat, newest window first and oldest-to-newest within it."""
        user_id = user_id or self.default_user_id
        return self._jobs_page('user_id=?', [user_id], limit, before)

    def log_summary(self, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock:
            jobs = self.db.execute('SELECT count(*) FROM jobs WHERE user_id=?', (user_id,)).fetchone()[0]
            row = self.db.execute("""
                SELECT
                    coalesce(sum(kind='model_metrics'), 0) AS model_calls,
                    coalesce(sum(kind='tool_metrics'), 0) AS tool_calls,
                    coalesce(sum(CASE WHEN kind='model_metrics' THEN json_extract(data, '$.prompt_tokens') ELSE 0 END), 0) AS prompt_tokens,
                    coalesce(sum(CASE WHEN kind='model_metrics' THEN json_extract(data, '$.completion_tokens') ELSE 0 END), 0) AS completion_tokens,
                    coalesce(sum(CASE WHEN kind='done' THEN json_extract(data, '$.seconds') ELSE 0 END), 0) AS total_seconds,
                    coalesce(sum(kind='approval_requested'), 0) AS approvals,
                    coalesce(sum(kind='policy_denied'), 0) AS blocked,
                    coalesce(sum(kind IN ('policy_alert','policy_redaction')), 0) AS alerts,
                    coalesce(sum(kind='error'), 0) AS errors
                FROM events JOIN jobs ON jobs.id=events.job_id
                WHERE jobs.user_id=?
            """, (user_id,)).fetchone()
            return dict(jobs=jobs, **dict(row))

    def _jobs_page(self, where, params, limit, before):
        with self.lock:
            query = 'SELECT * FROM jobs'
            if where:
                query += ' WHERE ' + where
            if before is not None:
                query += (' AND ' if where else ' WHERE ') + 'id<?'
                params = [*params, before]
            query += ' ORDER BY id DESC'
            if limit is not None:
                query, params = query + ' LIMIT ?', [*params, limit + 1]
            rows = self.db.execute(query, params).fetchall()
            has_more = limit is not None and len(rows) > limit
            jobs = [unpack(row) for row in rows[:limit]][::-1]
            ids = json.dumps([job['id'] for job in jobs])
            by_id = {job['id']: job for job in jobs}
            for job in jobs:
                job['events'], job['approvals'] = [], []
            for row in self.db.execute(
                    'SELECT * FROM events WHERE job_id IN (SELECT value FROM json_each(?)) ORDER BY id', (ids,)):
                by_id[row['job_id']]['events'].append(unpack(row))
            for row in self.db.execute(
                    'SELECT * FROM approvals WHERE job_id IN (SELECT value FROM json_each(?)) ORDER BY id', (ids,)):
                by_id[row['job_id']]['approvals'].append(unpack(row))
            return jobs, has_more

    def job(self, jid, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock:
            row = self.db.execute('SELECT * FROM jobs WHERE id=? AND user_id=?', (jid, user_id)).fetchone()
            return unpack(row)

    def queue(self, user_id=None):
        with self.lock:
            query = ("SELECT id,session_id,status FROM jobs "
                     "WHERE status IN ('queued','running','waiting_approval')")
            params = []
            if user_id is not None:
                query += ' AND user_id=?'
                params.append(user_id)
            return [dict(r) for r in self.db.execute(query + ' ORDER BY id', params)]

    def submit(self, sid, prompt, user_id=None):
        user_id = user_id or self.default_user_id
        if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 12000:
            raise ValueError('Message must contain 1–12000 characters')
        with self.lock, self.db:
            session = self.session(sid, user_id)
            queue = self.queue()
            if any(j['session_id'] == sid for j in queue):
                raise ValueError('This chat already has an unfinished request')
            if self.db.execute('SELECT count(*) FROM jobs WHERE session_id=?', (sid,)).fetchone()[0] >= 100:
                raise ValueError('The 100-message chat limit has been reached. Start a new chat.')
            if len(queue) >= 16:
                raise ValueError('The queue is full (16 requests)')
            profile = unpack(self.db.execute('SELECT * FROM profiles WHERE id=? AND user_id=?',
                                             (session['profile_id'], user_id)).fetchone())
            config = profile['config']
            connection = self.model_connection(user_id)
            if connection is not None:
                config['model_connection'] = connection
            cursor = self.db.execute(
                'INSERT INTO jobs(session_id,prompt,mode,config,created,user_id) VALUES (?,?,?,?,?,?)',
                (sid, prompt.strip(), session['mode'], json.dumps(config), time.time(), user_id))
            jid = cursor.lastrowid
            self.db.execute('UPDATE sessions SET title=?, updated=? WHERE id=?',
                            (prompt.strip()[:60] if session['title'] == 'New chat' else session['title'], time.time(), sid))
            self._event(jid, 'queued', {})
        return self.job(jid, user_id)

    def claim(self):
        with self.lock, self.db:
            if self.db.execute("SELECT 1 FROM jobs WHERE status='running'").fetchone():
                return None
            row = self.db.execute("SELECT id FROM jobs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
            if row is None:
                return None
            job = self._job_row(row['id'])
            started = time.time()
            self.db.execute("UPDATE jobs SET status='running', started=? WHERE id=?", (started, row['id']))
            self._event(row['id'], 'claimed', dict(
                queue_seconds=round(max(0, started - (job.get('created') or started)), 3)))
            return self._job_row(row['id'])

    def cancel(self, jid, user_id=None):
        user_id = user_id or self.default_user_id
        with self.lock, self.db:
            job = self.job(jid, user_id)
            if job['status'] in {'queued', 'waiting_approval'}:
                self.db.execute("UPDATE jobs SET status='cancelled', cancel_requested=1 WHERE id=?", (jid,))
                pending = self.db.execute(
                    "SELECT id,call_id FROM approvals WHERE job_id=? AND status='pending'", (jid,)).fetchall()
                self.db.execute("UPDATE approvals SET status='denied', resolved=? WHERE job_id=? AND status='pending'",
                                (time.time(), jid))
                for approval in pending:
                    self._event(jid, 'approval_resolved', dict(
                        id=approval['id'], decision='denied', call_id=approval['call_id']))
                self._event(jid, 'done', dict(status='cancelled'))
                self._prune_model_credentials(user_id)
            elif job['status'] == 'running':
                self.db.execute('UPDATE jobs SET cancel_requested=1 WHERE id=?', (jid,))

    def finish(self, jid, status, messages, **metrics):
        with self.lock, self.db:
            job = self._job_row(jid)
            self.db.execute('UPDATE sessions SET messages=?, updated=? WHERE id=?',
                            (json.dumps(messages, ensure_ascii=False), time.time(), job['session_id']))
            self.db.execute('UPDATE jobs SET status=?, runtime=NULL WHERE id=?', (status, jid))
            self._event(jid, 'done', dict(status=status, **metrics))
            self._prune_model_credentials(job['user_id'])

    def _job_row(self, jid):
        row = self.db.execute('SELECT * FROM jobs WHERE id=?', (jid,)).fetchone()
        return unpack(row)

    def approval_for_call(self, jid, call_id):
        with self.lock:
            row = self.db.execute('SELECT * FROM approvals WHERE job_id=? AND call_id=?',
                                  (jid, call_id)).fetchone()
            return unpack(row) if row else None

    def approvals(self, jid, user_id=None):
        self.job(jid, user_id)
        with self.lock:
            return [unpack(row) for row in self.db.execute(
                'SELECT * FROM approvals WHERE job_id=? ORDER BY id', (jid,))]

    def pause_for_approval(self, jid, runtime, request):
        payload = json.dumps(runtime, ensure_ascii=False)
        if len(payload.encode('utf-8')) > 262144:
            raise ValueError('Approval continuation exceeds the 256 KiB limit')
        with self.lock, self.db:
            job = self._job_row(jid)
            if job['status'] != 'running':
                raise ValueError('Only a running job can request approval')
            cursor = self.db.execute(
                '''INSERT INTO approvals(job_id,call_id,step,name,handler,arguments,reason,rule,details,created)
                   VALUES (?,?,?,?,?,?,?,?,?,?)''',
                (jid, request['call_id'], request['step'], request['name'], request['handler'],
                 json.dumps(request['arguments'], ensure_ascii=False), request['reason'],
                 json.dumps(request.get('rule', {}), ensure_ascii=False),
                 json.dumps(request.get('details', {}), ensure_ascii=False), time.time()))
            approval_id = cursor.lastrowid
            self.db.execute("UPDATE jobs SET status='waiting_approval', runtime=? WHERE id=?", (payload, jid))
            self._event(jid, 'approval_requested', dict(id=approval_id, **request))
            return unpack(self.db.execute('SELECT * FROM approvals WHERE id=?', (approval_id,)).fetchone())

    def resolve_approval(self, approval_id, decision, user_id=None):
        user_id = user_id or self.default_user_id
        if decision not in {'approved', 'denied', 'always_allow_domain', 'always_allow_action'}:
            raise ValueError('Unknown approval decision')
        with self.lock, self.db:
            approval = unpack(self.db.execute('SELECT * FROM approvals WHERE id=?', (approval_id,)).fetchone())
            if approval['status'] != 'pending':
                raise ValueError('Approval was already resolved')
            job = self.job(approval['job_id'], user_id)
            if job['status'] != 'waiting_approval':
                raise ValueError('Job is not waiting for approval')
            event = dict(id=approval_id, decision=decision, call_id=approval['call_id'])
            status = decision
            if decision in {'always_allow_domain', 'always_allow_action'}:
                session = self.session(job['session_id'], user_id)
                profile = unpack(self.db.execute(
                    'SELECT * FROM profiles WHERE id=? AND user_id=?', (session['profile_id'], user_id)).fetchone())
            if decision == 'always_allow_domain':
                if approval['handler'] not in {'http_request', 'curl'}:
                    raise ValueError('Permanent domain approval is only available for HTTP requests')
                domain = http_domain(approval['arguments'].get('url', ''))
                for config in [profile['config'], job['config']]:
                    domains = config['modules']['approvals'].setdefault('always_allow_http_domains', [])
                    if domain not in domains:
                        domains.append(domain)
                status = 'approved'
                event.update(decision='approved', scope='domain', domain=domain)
            elif decision == 'always_allow_action':
                if not approval.get('rule'):
                    raise ValueError('This approval cannot create a permanent action rule')
                if approval['handler'] == 'run_script' and 'fingerprint' not in approval['rule']:
                    raise ValueError('A script must exist and have a SHA256 before permanent approval')
                for config in [profile['config'], job['config']]:
                    actions = config['modules']['approvals'].setdefault('always_allow_actions', [])
                    if approval['rule'] not in actions:
                        actions.append(approval['rule'])
                status = 'approved'
                event.update(decision='approved', scope='action', rule=approval['rule'])
            if decision in {'always_allow_domain', 'always_allow_action'}:
                self.db.execute('UPDATE profiles SET config=? WHERE id=?',
                                (json.dumps(profile['config'], ensure_ascii=False), profile['id']))
                self.db.execute('UPDATE jobs SET config=? WHERE id=?',
                                (json.dumps(job['config'], ensure_ascii=False), job['id']))
            self.db.execute('UPDATE approvals SET status=?, resolved=? WHERE id=?',
                            (status, time.time(), approval_id))
            self.db.execute("UPDATE jobs SET status='queued' WHERE id=?", (job['id'],))
            self._event(job['id'], 'approval_resolved', event)
            return event

    def import_demo(self, user_id, bundle_path, workspace):
        """Copy the bundled lecture profiles, chats, jobs and audit events into one account."""
        user_id = user_id or self.default_user_id
        bundle = bundle_path if isinstance(bundle_path, dict) else json.loads(
            Path(bundle_path).read_text(encoding='utf-8'))
        profiles = bundle.get('profiles') or []
        sessions = bundle.get('sessions') or []
        jobs = bundle.get('jobs') or []
        events = bundle.get('events') or []
        approvals = bundle.get('approvals') or []
        if not isinstance(profiles, list) or not isinstance(sessions, list) or not isinstance(jobs, list):
            raise ValueError('Demo bundle is invalid')
        if self.db.execute('SELECT count(*) FROM sessions WHERE user_id=?', (user_id,)).fetchone()[0] + len(sessions) > 200:
            raise ValueError('The demo set does not fit: the 200-chat limit would be exceeded')
        profile_ids, session_ids, job_ids = {}, {}, {}
        with self.lock, self.db:
            for item in profiles:
                config = validate_config(item['config'], workspace)
                new_id = uuid.uuid4().hex[:12]
                profile_ids[item['id']] = new_id
                self.db.execute('INSERT INTO profiles(id,config,user_id) VALUES (?,?,?)',
                                (new_id, json.dumps(config, ensure_ascii=False), user_id))
            for item in sessions:
                new_id = uuid.uuid4().hex[:16]
                session_ids[item['id']] = new_id
                self.db.execute(
                    'INSERT INTO sessions VALUES (?,?,?,?,?,?,?,?,?)',
                    (new_id, item['title'], item['mode'], profile_ids[item['profile_id']],
                     json.dumps(item.get('messages') or [], ensure_ascii=False), item['updated'],
                     item.get('kind', ''), json.dumps(item.get('brief') or {}, ensure_ascii=False), user_id))
            for item in sorted(jobs, key=lambda value: value['id']):
                config = dict(item.get('config') or {})
                config.pop('model_connection', None)
                status = item.get('status') or 'error'
                if status not in {'complete', 'error', 'cancelled'}:
                    status = 'error'
                cursor = self.db.execute(
                    'INSERT INTO jobs(session_id,prompt,mode,config,status,cancel_requested,runtime,created,started,user_id) '
                    'VALUES (?,?,?,?,?,0,NULL,?,?,?)',
                    (session_ids[item['session_id']], item['prompt'], item['mode'],
                     json.dumps(config, ensure_ascii=False), status, item.get('created'), item.get('started'), user_id))
                job_ids[item['id']] = cursor.lastrowid
            last_hashes = {}
            for item in sorted(events, key=lambda value: (value['job_id'], value.get('id') or 0)):
                job_id = job_ids[item['job_id']]
                kind, data = item['kind'], item['data']
                created = item.get('created') or time.time()
                payload = json.dumps(data, ensure_ascii=False)
                if len(payload.encode('utf-8')) > 65536:
                    raise ValueError('Event exceeds the 64 KiB storage limit')
                prev_hash = last_hashes.get(job_id, '')
                stored_hash = self.event_hash(job_id, kind, payload, created, prev_hash)
                if item.get('tampered'):
                    stored_hash = '0' * 64
                self.db.execute(
                    'INSERT INTO events(job_id,kind,data,created,prev_hash,hash) VALUES (?,?,?,?,?,?)',
                    (job_id, kind, payload, created, prev_hash, stored_hash))
                last_hashes[job_id] = stored_hash
            for item in sorted(approvals, key=lambda value: value['id']):
                self.db.execute(
                    'INSERT INTO approvals(job_id,call_id,step,name,handler,arguments,reason,status,rule,details,created,resolved) '
                    'VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
                    (job_ids[item['job_id']], item['call_id'], item['step'], item['name'], item['handler'],
                     json.dumps(item.get('arguments') or {}, ensure_ascii=False), item['reason'],
                     item.get('status', 'pending'), json.dumps(item.get('rule') or {}, ensure_ascii=False),
                     json.dumps(item.get('details') or {}, ensure_ascii=False), item['created'],
                     item.get('resolved')))
        return dict(profiles=len(profiles), sessions=len(sessions), jobs=len(jobs),
                    events=len(events), approvals=len(approvals))
