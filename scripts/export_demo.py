"""Export the installed lecture chats into the demo bundle shipped with the web image.

    python3 scripts/export_demo.py --db data/harness.sqlite3 --out app/harness/demo/demo.json

The bundle contains profiles, sessions, jobs, events and approvals. Password hashes, user
accounts and model credentials are never exported. Jobs lose their model-connection snapshot:
the demo uses the importing account's own connection.
"""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path


def parsed(value, default):
    if value in (None, ''):
        return default
    return json.loads(value)


def event_hash(job_id, kind, payload, created, prev_hash):
    material = json.dumps([job_id, kind, payload, created, prev_hash], ensure_ascii=False)
    return hashlib.sha256(material.encode('utf-8')).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--user', help='export only this username (recommended when the database has several accounts)')
    args = parser.parse_args()
    db = sqlite3.connect(f'file:{args.db}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    user_id = None
    if args.user:
        row = db.execute('SELECT id FROM users WHERE username=?', (args.user,)).fetchone()
        if row is None:
            raise SystemExit(f'unknown user: {args.user}')
        user_id = row['id']
    user_filter = ' WHERE user_id=?' if user_id else ''
    job_filter = ' WHERE j.user_id=?' if user_id else ''
    params = (user_id,) if user_id else ()
    bundle = {'version': 1, 'profiles': [], 'sessions': [], 'jobs': [], 'events': [], 'approvals': []}
    for row in db.execute('SELECT id, config FROM profiles' + user_filter + ' ORDER BY rowid', params):
        config = json.loads(row['config'])
        if config.get('name') == 'File assistant':
            continue
        bundle['profiles'].append({'id': row['id'], 'config': config})
    for row in db.execute('SELECT * FROM sessions' + user_filter + ' ORDER BY updated DESC', params):
        bundle['sessions'].append({
            'id': row['id'], 'title': row['title'], 'mode': row['mode'], 'profile_id': row['profile_id'],
            'messages': parsed(row['messages'], []), 'updated': row['updated'], 'kind': row['kind'],
            'brief': parsed(row['brief'], {}),
        })
    for row in db.execute('SELECT * FROM jobs' + user_filter + ' ORDER BY id', params):
        config = parsed(row['config'], {})
        config.pop('model_connection', None)
        bundle['jobs'].append({
            'id': row['id'], 'session_id': row['session_id'], 'prompt': row['prompt'], 'mode': row['mode'],
            'config': config, 'status': row['status'], 'created': row['created'], 'started': row['started'],
        })
    for row in db.execute('SELECT e.id,e.job_id,e.kind,e.data,e.created,e.prev_hash,e.hash FROM events e JOIN jobs j ON j.id=e.job_id' + job_filter + ' ORDER BY e.job_id,e.id', params):
        payload = row['data']
        tampered = row['hash'] != event_hash(row['job_id'], row['kind'], payload, row['created'], row['prev_hash'])
        bundle['events'].append({
            'id': row['id'], 'job_id': row['job_id'], 'kind': row['kind'],
            'data': parsed(payload, {}), 'created': row['created'], 'tampered': tampered,
        })
    for row in db.execute('SELECT a.* FROM approvals a JOIN jobs j ON j.id=a.job_id' + job_filter + ' ORDER BY a.id', params):
        bundle['approvals'].append({
            'id': row['id'], 'job_id': row['job_id'], 'call_id': row['call_id'], 'step': row['step'],
            'name': row['name'], 'handler': row['handler'],
            'arguments': parsed(row['arguments'], {}), 'reason': row['reason'], 'status': row['status'],
            'rule': parsed(row['rule'], {}), 'details': parsed(row['details'], {}),
            'created': row['created'], 'resolved': row['resolved'],
        })
    db.close()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(bundle, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    print({key: len(value) if isinstance(value, list) else value for key, value in bundle.items()})


if __name__ == '__main__':
    main()
