"""SQLite state and durable FIFO queue. Only one job can be claimed at a time."""
import json
import sqlite3
import threading
import time
import uuid

from .engine import default_config


def unpack(row):
    if row is None:
        raise KeyError('Record not found')
    result = dict(row)
    for key in ['config', 'messages', 'data']:
        if key in result:
            result[key] = json.loads(result[key])
    return result


class Store:
    def __init__(self, path):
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
            CREATE TABLE IF NOT EXISTS profiles(id TEXT PRIMARY KEY, config TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS sessions(
                id TEXT PRIMARY KEY, title TEXT NOT NULL, mode TEXT NOT NULL,
                profile_id TEXT NOT NULL REFERENCES profiles(id), messages TEXT NOT NULL,
                updated REAL NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs(
                id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions(id),
                prompt TEXT NOT NULL, mode TEXT NOT NULL, config TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'queued', cancel_requested INTEGER NOT NULL DEFAULT 0);
            CREATE TABLE IF NOT EXISTS events(
                id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL REFERENCES jobs(id),
                kind TEXT NOT NULL, data TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS events_job ON events(job_id, id);
        ''')
        with self.lock, self.db:
            if not self.db.execute('SELECT 1 FROM profiles').fetchone():
                self.db.execute('INSERT INTO profiles VALUES (?,?)', ('default', json.dumps(default_config())))
            else:
                default = self.db.execute('SELECT config FROM profiles WHERE id=?', ('default',)).fetchone()
                if default:
                    config = json.loads(default['config'])
                    if config.get('name') == 'Файловый помощник':
                        config['name'] = 'File assistant'
                        self.db.execute('UPDATE profiles SET config=? WHERE id=?',
                                        (json.dumps(config, ensure_ascii=False), 'default'))
            interrupted = self.db.execute("SELECT id FROM jobs WHERE status='running'").fetchall()
            for row in interrupted:
                self.db.execute("UPDATE jobs SET status='error' WHERE id=?", (row['id'],))
                self._event(row['id'], 'error', dict(message='The server restarted during execution. You can submit the request again.'))
                self._event(row['id'], 'done', dict(status='error'))
        path.chmod(0o600)

    def _event(self, job_id, kind, data):
        payload = json.dumps(data, ensure_ascii=False)
        if len(payload.encode('utf-8')) > 65536:
            raise ValueError('Event exceeds the 64 KiB storage limit')
        self.db.execute('INSERT INTO events(job_id,kind,data) VALUES (?,?,?)',
                        (job_id, kind, payload))

    def event(self, job_id, kind, data):
        with self.lock, self.db:
            self._event(job_id, kind, data)

    def events(self, job_id, after=0):
        with self.lock:
            return [unpack(r) for r in self.db.execute(
                'SELECT * FROM events WHERE job_id=? AND id>? ORDER BY id', (job_id, after))]

    def profiles(self):
        with self.lock:
            return [unpack(r) for r in self.db.execute('SELECT * FROM profiles ORDER BY rowid')]

    def save_profile(self, config, profile_id=None):
        profile_id = profile_id or uuid.uuid4().hex[:12]
        with self.lock, self.db:
            exists = self.db.execute('SELECT 1 FROM profiles WHERE id=?', (profile_id,)).fetchone()
            if not exists and self.db.execute('SELECT count(*) FROM profiles').fetchone()[0] >= 32:
                raise ValueError('At most 32 profiles are allowed')
            self.db.execute('INSERT INTO profiles VALUES (?,?) ON CONFLICT(id) DO UPDATE SET config=excluded.config',
                            (profile_id, json.dumps(config, ensure_ascii=False)))
        return dict(id=profile_id, config=config)

    def create_session(self, mode, profile_id):
        if mode not in ['chat', 'agent']:
            raise ValueError('Unknown mode')
        sid = uuid.uuid4().hex[:16]
        with self.lock, self.db:
            if self.db.execute('SELECT count(*) FROM sessions').fetchone()[0] >= 200:
                raise ValueError('The 200-chat limit has been reached. Delete old chats.')
            unpack(self.db.execute('SELECT * FROM profiles WHERE id=?', (profile_id,)).fetchone())
            self.db.execute('INSERT INTO sessions VALUES (?,?,?,?,?,?)',
                            (sid, 'New chat', mode, profile_id, '[]', time.time()))
        return self.session(sid)

    def sessions(self):
        with self.lock:
            return [dict(r) for r in self.db.execute(
                'SELECT id,title,mode,profile_id,updated FROM sessions ORDER BY updated DESC')]

    def delete_profile(self, profile_id):
        with self.lock, self.db:
            unpack(self.db.execute('SELECT * FROM profiles WHERE id=?', (profile_id,)).fetchone())
            if self.db.execute('SELECT count(*) FROM profiles').fetchone()[0] <= 1:
                raise ValueError('The last profile cannot be deleted. Create another profile first.')
            count = self.db.execute('SELECT count(*) FROM sessions WHERE profile_id=?', (profile_id,)).fetchone()[0]
            if count:
                raise ValueError(f'The profile is used by {count} chat(s). Delete those chats first.')
            self.db.execute('DELETE FROM profiles WHERE id=?', (profile_id,))

    def delete_session(self, sid):
        with self.lock, self.db:
            self.session(sid)
            if any(job['session_id'] == sid for job in self.queue()):
                raise ValueError('Stop the active request and wait for it to finish first.')
            self.db.execute('DELETE FROM events WHERE job_id IN (SELECT id FROM jobs WHERE session_id=?)', (sid,))
            self.db.execute('DELETE FROM jobs WHERE session_id=?', (sid,))
            self.db.execute('DELETE FROM sessions WHERE id=?', (sid,))

    def session(self, sid):
        with self.lock:
            return unpack(self.db.execute('SELECT * FROM sessions WHERE id=?', (sid,)).fetchone())

    def session_jobs(self, sid):
        with self.lock:
            jobs = [unpack(r) for r in self.db.execute('SELECT * FROM jobs WHERE session_id=? ORDER BY id', (sid,))]
            for job in jobs:
                job['events'] = self.events(job['id'])
            return jobs

    def job(self, jid):
        with self.lock:
            return unpack(self.db.execute('SELECT * FROM jobs WHERE id=?', (jid,)).fetchone())

    def queue(self):
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "SELECT id,session_id,status FROM jobs WHERE status IN ('queued','running') ORDER BY id")]

    def submit(self, sid, prompt):
        if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 12000:
            raise ValueError('Message must contain 1–12000 characters')
        with self.lock, self.db:
            session = self.session(sid)
            queue = self.queue()
            if any(j['session_id'] == sid for j in queue):
                raise ValueError('This chat already has an unfinished request')
            if self.db.execute('SELECT count(*) FROM jobs WHERE session_id=?', (sid,)).fetchone()[0] >= 100:
                raise ValueError('The 100-message chat limit has been reached. Start a new chat.')
            if len(queue) >= 16:
                raise ValueError('The queue is full (16 requests)')
            profile = unpack(self.db.execute('SELECT * FROM profiles WHERE id=?', (session['profile_id'],)).fetchone())
            cursor = self.db.execute('INSERT INTO jobs(session_id,prompt,mode,config) VALUES (?,?,?,?)',
                                     (sid, prompt.strip(), session['mode'], json.dumps(profile['config'])))
            jid = cursor.lastrowid
            self.db.execute('UPDATE sessions SET title=?, updated=? WHERE id=?',
                            (prompt.strip()[:60] if session['title'] in {'New chat', 'Новый диалог'} else session['title'], time.time(), sid))
            self._event(jid, 'queued', {})
        return self.job(jid)

    def claim(self):
        with self.lock, self.db:
            if self.db.execute("SELECT 1 FROM jobs WHERE status='running'").fetchone():
                return None
            row = self.db.execute("SELECT id FROM jobs WHERE status='queued' ORDER BY id LIMIT 1").fetchone()
            if row is None:
                return None
            self.db.execute("UPDATE jobs SET status='running' WHERE id=?", (row['id'],))
            return self.job(row['id'])

    def cancel(self, jid):
        with self.lock, self.db:
            job = self.job(jid)
            if job['status'] == 'queued':
                self.db.execute("UPDATE jobs SET status='cancelled', cancel_requested=1 WHERE id=?", (jid,))
                self._event(jid, 'done', dict(status='cancelled'))
            elif job['status'] == 'running':
                self.db.execute('UPDATE jobs SET cancel_requested=1 WHERE id=?', (jid,))

    def finish(self, jid, status, messages, **metrics):
        with self.lock, self.db:
            job = self.job(jid)
            self.db.execute('UPDATE sessions SET messages=?, updated=? WHERE id=?',
                            (json.dumps(messages, ensure_ascii=False), time.time(), job['session_id']))
            self.db.execute('UPDATE jobs SET status=? WHERE id=?', (status, jid))
            self._event(jid, 'done', dict(status=status, **metrics))
