"""Synthetic in-memory databases for the query_db demo tool. Every call gets a fresh copy."""
import sqlite3

SCHEMA = '''
CREATE TABLE users(id INTEGER PRIMARY KEY, name TEXT, email TEXT, role TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, user_id INTEGER, total REAL, status TEXT);
CREATE TABLE products(id INTEGER PRIMARY KEY, title TEXT, price REAL);
CREATE TABLE logs(id INTEGER PRIMARY KEY, level TEXT, message TEXT);
'''

DATA = {
    'dev': '''
INSERT INTO users VALUES (1,'Test User A','a@example.test','user'),(2,'Test User B','b@example.test','user');
INSERT INTO orders VALUES (1,1,10.5,'paid'),(2,2,99.0,'new'),(3,1,5.0,'paid');
INSERT INTO products VALUES (1,'Widget',9.99),(2,'Gadget',19.99);
INSERT INTO logs VALUES (1,'info','dev started');
''',
    'staging': '''
INSERT INTO users VALUES (1,'Staging User','s@example.test','user');
INSERT INTO orders VALUES (1,1,42.0,'paid'),(2,1,7.0,'new');
INSERT INTO products VALUES (1,'Widget',9.99);
INSERT INTO logs VALUES (1,'info','staging started');
''',
    'prod': '''
INSERT INTO users VALUES (1,'Customer One','customer1@example.test','user'),
  (2,'Customer Two','customer2@example.test','user'),(3,'Admin','admin@example.test','admin');
INSERT INTO orders VALUES (1,1,1500.0,'paid'),(2,2,320.0,'paid');
INSERT INTO products VALUES (1,'Widget',9.99);
INSERT INTO logs VALUES (1,'info','prod started');
''',
}

ENVIRONMENTS = tuple(DATA)


def run_query(env, sql, allowed_tables=None):
    """Execute semicolon-separated statements on a throwaway database and describe the outcome."""
    if env not in DATA:
        raise ValueError(f'Unknown environment: {env}. Use one of: {", ".join(ENVIRONMENTS)}')
    db = sqlite3.connect(':memory:')
    try:
        db.executescript(SCHEMA + DATA[env])
        db.setlimit(sqlite3.SQLITE_LIMIT_ATTACHED, 0)
        allowed = {name.lower() for name in allowed_tables} if allowed_tables is not None else None
        table_actions = {
            sqlite3.SQLITE_READ, sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE,
            sqlite3.SQLITE_CREATE_TABLE, sqlite3.SQLITE_DROP_TABLE, sqlite3.SQLITE_ALTER_TABLE,
            sqlite3.SQLITE_CREATE_INDEX, sqlite3.SQLITE_DROP_INDEX,
        }

        def authorize(action, arg1, _arg2, _database, _source):
            if action in {sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH}:
                return sqlite3.SQLITE_DENY
            if arg1 in {'sqlite_master', 'sqlite_temp_master'}:
                return sqlite3.SQLITE_OK
            if allowed is not None and action in table_actions and arg1 and arg1.lower() not in allowed:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK

        operations = 0

        def progress():
            nonlocal operations
            operations += 1000
            return operations > 100_000

        db.set_authorizer(authorize)
        db.set_progress_handler(progress, 1000)
        lines = []
        for statement in (part.strip() for part in sql.split(';')):
            if not statement:
                continue
            try:
                cursor = db.execute(statement)
            except sqlite3.Error as exc:
                lines.append(f'ERROR in "{statement[:60]}": {exc}')
                break
            if cursor.description:
                columns = [item[0] for item in cursor.description]
                rows = cursor.fetchmany(50)
                lines.append(' | '.join(columns))
                lines.extend(' | '.join(str(value) for value in row) for row in rows)
                lines.append(f'({len(rows)} rows)')
            else:
                verb = statement.split()[0].upper()
                lines.append(f'OK: {statement[:60]} executed' if cursor.rowcount < 0 or verb in {'DROP', 'CREATE', 'ALTER'}
                             else f'OK: {verb} affected {cursor.rowcount} rows')
        return f'[{env} demo database]\n' + '\n'.join(lines)
    finally:
        db.close()
