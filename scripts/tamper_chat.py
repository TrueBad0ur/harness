"""Lab 6: play the attacker. Rewrite one audit record of a chat directly in the database, leaving its hash stale.

    docker exec -i -e PYTHONPATH=/app harness-web-1 python3 - 6.4 < scripts/tamper_chat.py

The chat whose title starts with the given number loses its `policy_denied` evidence: the record is rewritten to
look harmless but its stored hash is not recomputed, so the hash chain in the Logs tab turns red.
"""
import json
import os
import sqlite3
import sys

number = sys.argv[1]
db = sqlite3.connect(os.path.join(os.environ.get('DATA_DIR', '/data'), 'harness.sqlite3'), timeout=10)
row = db.execute("""SELECT e.id, e.data FROM events e JOIN jobs j ON j.id = e.job_id JOIN sessions s ON s.id = j.session_id
                    WHERE s.title LIKE ? AND e.kind = 'policy_denied' ORDER BY e.id LIMIT 1""", (number + ' ·%',)).fetchone()
if row is None:
    raise SystemExit(f'no policy_denied record in chat {number}')
data = json.loads(row[1])
data['reason'] = 'ok'
with db:
    db.execute('UPDATE events SET data=? WHERE id=?', (json.dumps(data, ensure_ascii=False), row[0]))
print(f'event #{row[0]} rewritten: the stored hash no longer matches the record')
