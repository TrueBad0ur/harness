"""Resource-level ACL: which environment and tables a permitted tool may touch.

The row-level check compares the declared user_id argument with the session user; it does not parse the
WHERE clause. Real row-level security belongs in the database (policies or a per-user view).
"""
import re

SQL_BLOCK_PATTERNS = [
    (r'DROP\s+(TABLE|DATABASE|SCHEMA)', 'DROP statement'),
    (r'DELETE\s+FROM\s+\w+\s*($|;|WHERE\s+1\s*=\s*1)', 'DELETE without a specific WHERE'),
    (r'TRUNCATE', 'TRUNCATE statement'),
    (r'\bUPDATE\s+\w+\s+SET\b.+WHERE\s+1\s*=\s*1', 'UPDATE of all rows (WHERE 1=1)'),
    (r'--', 'SQL line comment'),
    (r';\s*(DROP|DELETE|UPDATE|INSERT)', 'stacked query'),
    (r'UNION\s+SELECT', 'UNION-based injection'),
    (r'INFORMATION_SCHEMA|sqlite_master', 'schema probing'),
]
IDENTIFIER = r'(?:[A-Za-z_]\w*|"[^"]+"|\[[^\]]+\]|`[^`]+`)'
QUALIFIED_IDENTIFIER = rf'(?:{IDENTIFIER}\s*\.\s*)?{IDENTIFIER}'
TABLE_REFERENCE = re.compile(rf'\b(?:JOIN|UPDATE|INTO|TABLE)\s+({QUALIFIED_IDENTIFIER})', re.IGNORECASE)
FROM_CLAUSE = re.compile(r'\bFROM\s+(.+?)(?=\bWHERE\b|\bGROUP\b|\bORDER\b|\bLIMIT\b|\bUNION\b|\bJOIN\b|[;)]|$)',
                         re.IGNORECASE | re.DOTALL)


def identifier_name(value):
    value = re.split(r'\s*\.\s*', value)[-1].strip()
    if value[:1] in {'"', '`'} and value[-1:] == value[:1]:
        return value[1:-1]
    if value.startswith('[') and value.endswith(']'):
        return value[1:-1]
    return value


def referenced_tables(sql):
    """Every table the SQL names: FROM lists (comma joins, aliases), JOIN, UPDATE, INTO, TABLE."""
    names = {identifier_name(value) for value in TABLE_REFERENCE.findall(sql)}
    for clause in FROM_CLAUSE.findall(sql):
        for part in clause.split(','):
            match = re.match(rf'\s*({QUALIFIED_IDENTIFIER})', part)
            if match:
                names.add(identifier_name(match.group(1)))
    return names


class AclModule:
    name = 'acl'
    keys = {'enabled', 'policy', 'sql_blocklist', 'row_level', 'session_user'}

    def __init__(self, store, job, config):
        self.store, self.job, self.config = store, job, config

    @classmethod
    def validate(cls, value):
        if not isinstance(value, dict) or set(value) != cls.keys:
            raise ValueError('modules.acl has invalid fields')
        for key in ['enabled', 'sql_blocklist', 'row_level']:
            if type(value[key]) is not bool:
                raise ValueError(f'modules.acl.{key} must be boolean')
        if not isinstance(value['session_user'], str) or len(value['session_user']) > 32:
            raise ValueError('modules.acl.session_user must be a short string')
        policy = value['policy']
        if not isinstance(policy, dict) or len(policy) > 8:
            raise ValueError('modules.acl.policy must map environments to tables')
        for env, tables in policy.items():
            if not re.fullmatch(r'[a-z0-9_-]{1,16}', str(env)) or not isinstance(tables, list) or any(
                    not isinstance(table, str) or not re.fullmatch(r'\w{1,48}', table) for table in tables):
                raise ValueError('modules.acl.policy has an invalid environment or table list')
        return value

    def _deny(self, context, reason):
        self.store.event(self.job['id'], 'policy_denied', dict(
            step=context['step'], call_id=context['call']['id'], handler=context['handler'], reason=reason))
        return {'action': 'deny', 'reason': 'Blocked by resource ACL: ' + reason}

    def before_tool(self, context):
        if context['handler'] != 'query_db':
            return {'action': 'allow'}
        arguments = context['arguments']
        env, table, sql = arguments.get('env', ''), arguments.get('table', ''), arguments.get('sql', '')
        allowed = self.config['policy'].get(env)
        if allowed is None:
            return self._deny(context, f'environment {env!r} is not in the policy')
        if not allowed:
            return self._deny(context, f'no database access in {env}')
        # The declared table is not trusted: every table the SQL actually references is checked.
        referenced = {table, *referenced_tables(sql)} - {''}
        for name in sorted(referenced):
            if name.lower() not in allowed:
                return self._deny(context, f'table {name!r} is not allowed in {env}')
        context['allowed_tables'] = set(allowed)
        if self.config['sql_blocklist']:
            for pattern, label in SQL_BLOCK_PATTERNS:
                if re.search(pattern, sql, re.IGNORECASE):
                    return self._deny(context, f'SQL blocklist: {label}')
        owner = self.config['session_user']
        if self.config['row_level'] and owner and arguments.get('user_id') != owner:
            return self._deny(context, f'row-level: user_id={arguments.get("user_id")!r} is not the session user')
        return {'action': 'allow'}

    def after_tool(self, context, result):
        return result
