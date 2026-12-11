"""Export the installed lecture chats into the demo bundle shipped with the web image.

    python3 scripts/export_demo.py --db data/harness.sqlite3 --out app/harness/demo/demo.json

The bundle contains profiles, sessions, jobs, events and approvals. Password hashes, user
accounts and model credentials are never exported. Jobs lose their model-connection snapshot:
the demo uses the importing account's own connection.
"""
import argparse
import json
import sqlite3
from pathlib import Path


def parsed(value, default):
    if value in (None, ''):
        return default
    return json.loads(value)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    db = sqlite3.connect(f'file:{args.db}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    bundle = {'version': 1, 'profiles': [], 'sessions': [], 'jobs': [], 'events': [], 'approvals': []}
    for row in db.execute('SELECT id, config FROM profiles ORDER BY rowid'):
        bundle['profiles'].append({'id': row['id'], 'config': json.loads(row['config'])})
    for row in db.execute('SELECT * FROM sessions ORDER BY updated DESC'):
        bundle['sessions'].append({
            'id': row['id'], 'title': row['title'], 'mode': row['mode'], 'profile_id': row['profile_id'],
            'messages': parsed(row['messages'], []), 'updated': row['updated'], 'kind': row['kind'],
            'brief': parsed(row['brief'], {}),
        })
    for row in db.execute('SELECT * FROM jobs ORDER BY id'):
        config = parsed(row['config'], {})
        config.pop('model_connection', None)
        bundle['jobs'].append({
            'id': row['id'], 'session_id': row['session_id'], 'prompt': row['prompt'], 'mode': row['mode'],
            'config': config, 'status': row['status'], 'created': row['created'], 'started': row['started'],
        })
    for row in db.execute('SELECT id, job_id, kind, data, created FROM events ORDER BY job_id, id'):
        bundle['events'].append({
            'id': row['id'], 'job_id': row['job_id'], 'kind': row['kind'],
            'data': parsed(row['data'], {}), 'created': row['created'],
        })
    for row in db.execute('SELECT * FROM approvals ORDER BY id'):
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
