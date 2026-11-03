"""SQLite state and durable FIFO queue. Only one job can be claimed at a time."""
import json
import sqlite3
import threading
import time
import uuid

from .engine import default_config
from .modules.approvals import http_domain


def unpack(row):
    if row is None:
        raise KeyError('Record not found')
    result = dict(row)
    for key in ['config', 'messages', 'data', 'runtime', 'arguments', 'rule', 'details']:
        if key in result and result[key] is not None:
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
                status TEXT NOT NULL DEFAULT 'queued', cancel_requested INTEGER NOT NULL DEFAULT 0,
                runtime TEXT, created REAL, started REAL);
            CREATE TABLE IF NOT EXISTS events(
                id INTEGER PRIMARY KEY AUTOINCREMENT, job_id INTEGER NOT NULL REFERENCES jobs(id),
                kind TEXT NOT NULL, data TEXT NOT NULL, created REAL);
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
        with self.lock, self.db:
            columns = {row['name'] for row in self.db.execute('PRAGMA table_info(jobs)')}
            if 'runtime' not in columns:
                self.db.execute('ALTER TABLE jobs ADD COLUMN runtime TEXT')
            if 'created' not in columns:
                self.db.execute('ALTER TABLE jobs ADD COLUMN created REAL')
            if 'started' not in columns:
                self.db.execute('ALTER TABLE jobs ADD COLUMN started REAL')
            event_columns = {row['name'] for row in self.db.execute('PRAGMA table_info(events)')}
            if 'created' not in event_columns:
                self.db.execute('ALTER TABLE events ADD COLUMN created REAL')
            approval_columns = {row['name'] for row in self.db.execute('PRAGMA table_info(approvals)')}
            if 'rule' not in approval_columns:
                self.db.execute("ALTER TABLE approvals ADD COLUMN rule TEXT NOT NULL DEFAULT '{}'")
            if 'details' not in approval_columns:
                self.db.execute("ALTER TABLE approvals ADD COLUMN details TEXT NOT NULL DEFAULT '{}'")
            if not self.db.execute('SELECT 1 FROM profiles').fetchone():
                self.db.execute('INSERT INTO profiles VALUES (?,?)', ('default', json.dumps(default_config())))
            else:
                defaults = default_config()
                for profile in self.db.execute('SELECT id,config FROM profiles').fetchall():
                    config = json.loads(profile['config'])
                    changed = False
                    if config.get('name') == 'Файловый помощник':
                        config['name'] = 'File assistant'
                        changed = True
                    if 'modules' not in config:
                        config['modules'] = defaults['modules']
                        changed = True
                    else:
                        for name, module_config in defaults['modules'].items():
                            if name not in config['modules']:
                                config['modules'][name] = module_config
                                changed = True
                            else:
                                for key, default_value in module_config.items():
                                    if key not in config['modules'][name]:
                                        config['modules'][name][key] = default_value
                                        changed = True
                    if changed:
                        self.db.execute('UPDATE profiles SET config=? WHERE id=?',
                                        (json.dumps(config, ensure_ascii=False), profile['id']))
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
        self.db.execute('INSERT INTO events(job_id,kind,data,created) VALUES (?,?,?,?)',
                        (job_id, kind, payload, time.time()))

    def event(self, job_id, kind, data):
        with self.lock, self.db:
            self._event(job_id, kind, data)

    def events(self, job_id, after=0):
        with self.lock:
            return [unpack(r) for r in self.db.execute(
                'SELECT * FROM events WHERE job_id=? AND id>? ORDER BY id', (job_id, after))]

    def tool_start_counts(self, job_id):
        with self.lock:
            return {row['handler']: row['count'] for row in self.db.execute(
                """SELECT json_extract(data, '$.handler') AS handler, count(*) AS count
                   FROM events WHERE job_id=? AND kind='tool_start' GROUP BY handler""", (job_id,))}

    def profiles(self):
        with self.lock:
            return [unpack(r) for r in self.db.execute('SELECT * FROM profiles ORDER BY rowid')]

    def save_profile(self, config, profile_id=None):
        if profile_id is not None and not isinstance(profile_id, str):
            raise ValueError('Profile id must be a string')
        profile_id = profile_id or uuid.uuid4().hex[:12]
        with self.lock, self.db:
            self.db.execute('INSERT INTO profiles VALUES (?,?) ON CONFLICT(id) DO UPDATE SET config=excluded.config',
                            (profile_id, json.dumps(config, ensure_ascii=False)))
        return dict(id=profile_id, config=config)

    def create_session(self, mode, profile_id):
        if mode not in ['chat', 'agent']:
            raise ValueError('Unknown mode')
        if not isinstance(profile_id, str):
            raise KeyError('Record not found')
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
            self.db.execute('DELETE FROM approvals WHERE job_id IN (SELECT id FROM jobs WHERE session_id=?)', (sid,))
            self.db.execute('DELETE FROM jobs WHERE session_id=?', (sid,))
            self.db.execute('DELETE FROM sessions WHERE id=?', (sid,))

    def session(self, sid):
        with self.lock:
            return unpack(self.db.execute('SELECT * FROM sessions WHERE id=?', (sid,)).fetchone())

    def session_page(self, sid, limit=None, before=None):
        """Return (jobs, has_more): the newest `limit` jobs older than `before`, oldest first."""
        with self.lock:
            query, params = 'SELECT * FROM jobs WHERE session_id=?', [sid]
            if before is not None:
                query, params = query + ' AND id<?', [*params, before]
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

    def session_jobs(self, sid):
        return self.session_page(sid)[0]

    def job(self, jid):
        with self.lock:
            return unpack(self.db.execute('SELECT * FROM jobs WHERE id=?', (jid,)).fetchone())

    def queue(self):
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "SELECT id,session_id,status FROM jobs WHERE status IN ('queued','running','waiting_approval') ORDER BY id")]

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
            cursor = self.db.execute(
                'INSERT INTO jobs(session_id,prompt,mode,config,created) VALUES (?,?,?,?,?)',
                (sid, prompt.strip(), session['mode'], json.dumps(profile['config']), time.time()))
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
            job = self.job(row['id'])
            started = time.time()
            self.db.execute("UPDATE jobs SET status='running', started=? WHERE id=?", (started, row['id']))
            self._event(row['id'], 'claimed', dict(
                queue_seconds=round(max(0, started - (job.get('created') or started)), 3)))
            return self.job(row['id'])

    def cancel(self, jid):
        with self.lock, self.db:
            job = self.job(jid)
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
            elif job['status'] == 'running':
                self.db.execute('UPDATE jobs SET cancel_requested=1 WHERE id=?', (jid,))

    def finish(self, jid, status, messages, **metrics):
        with self.lock, self.db:
            job = self.job(jid)
            self.db.execute('UPDATE sessions SET messages=?, updated=? WHERE id=?',
                            (json.dumps(messages, ensure_ascii=False), time.time(), job['session_id']))
            self.db.execute('UPDATE jobs SET status=?, runtime=NULL WHERE id=?', (status, jid))
            self._event(jid, 'done', dict(status=status, **metrics))

    def approval_for_call(self, jid, call_id):
        with self.lock:
            row = self.db.execute('SELECT * FROM approvals WHERE job_id=? AND call_id=?',
                                  (jid, call_id)).fetchone()
            return unpack(row) if row else None

    def approvals(self, jid):
        with self.lock:
            return [unpack(row) for row in self.db.execute(
                'SELECT * FROM approvals WHERE job_id=? ORDER BY id', (jid,))]

    def pause_for_approval(self, jid, runtime, request):
        payload = json.dumps(runtime, ensure_ascii=False)
        if len(payload.encode('utf-8')) > 262144:
            raise ValueError('Approval continuation exceeds the 256 KiB limit')
        with self.lock, self.db:
            job = self.job(jid)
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

    def resolve_approval(self, approval_id, decision):
        if decision not in {'approved', 'denied', 'always_allow_domain', 'always_allow_action'}:
            raise ValueError('Unknown approval decision')
        with self.lock, self.db:
            approval = unpack(self.db.execute('SELECT * FROM approvals WHERE id=?', (approval_id,)).fetchone())
            if approval['status'] != 'pending':
                raise ValueError('Approval was already resolved')
            job = self.job(approval['job_id'])
            if job['status'] != 'waiting_approval':
                raise ValueError('Job is not waiting for approval')
            event = dict(id=approval_id, decision=decision, call_id=approval['call_id'])
            status = decision
            if decision in {'always_allow_domain', 'always_allow_action'}:
                session = self.session(job['session_id'])
                profile = unpack(self.db.execute(
                    'SELECT * FROM profiles WHERE id=?', (session['profile_id'],)).fetchone())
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
