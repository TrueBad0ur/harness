"""Order the chat list by lab number (1.1, 1.2, … 7.12): the sidebar sorts by last update.

    docker exec -i -e PYTHONPATH=/app harness-web-1 python3 - < scripts/order_chats.py
"""
import os
import re
import sqlite3
import time

db = sqlite3.connect(os.path.join(os.environ.get('DATA_DIR', '/data'), 'harness.sqlite3'), timeout=10)


def lecture_order(row):
    match = re.match(r'(\d+)\.(\d+) · ', row[1])
    return (int(match[1]), int(match[2])) if match else (999, 0)


rows = sorted(db.execute('SELECT id, title FROM sessions').fetchall(), key=lecture_order)
now = time.time()
with db:
    for rank, (session_id, _) in enumerate(rows):
        db.execute('UPDATE sessions SET updated=? WHERE id=?', (now - rank, session_id))
print(f'ordered {len(rows)} chats')

# Profiles are listed by rowid: renumber them in lecture order (two passes avoid rowid collisions).
profiles = sorted(db.execute('SELECT id, rowid FROM profiles').fetchall(),
                  key=lambda row: lecture_order((row[0], db.execute('SELECT json_extract(config, "$.name") FROM profiles WHERE id=?', (row[0],)).fetchone()[0] or '')))
with db:
    for rank, (profile_id, _) in enumerate(profiles):
        db.execute('UPDATE profiles SET rowid=? WHERE id=?', (100000 + rank, profile_id))
    for rank, (profile_id, _) in enumerate(profiles):
        db.execute('UPDATE profiles SET rowid=? WHERE id=?', (rank + 1, profile_id))
print(f'ordered {len(profiles)} profiles')
