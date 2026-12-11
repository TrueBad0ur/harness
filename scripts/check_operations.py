"""Verify the extended operation catalog inside the deployed web container."""
import shutil
import tempfile
from pathlib import Path

from harness.agent import CATALOG, Tools


EXPECTED = {
    'list_files', 'read_file', 'write_file', 'search_text', 'file_info',
    'tree', 'sha256', 'make_directory', 'append_file', 'replace_text',
    'copy_path', 'move_path', 'delete_path', 'chmod', 'http_request',
    'curl', 'run_script', 'query_db', 'star_repo', 'npm_install',
    'send_email', 'run_tests', 'git_commit', 'run_shell', 'mcp_call',
}


def definition(handler):
    return dict(name=handler, handler=handler, description=handler,
                scope='.', enabled=True)


root = Path(tempfile.mkdtemp(prefix='harness-op-', dir='/workspace'))
try:
    script = root / 'hello.sh'
    script.write_text('#!/bin/bash\nprintf "script:%s\\n" "$1"\n', encoding='utf-8')
    tools = Tools(root, [definition('chmod'), definition('run_script'),
                         definition('http_request'), definition('curl')], writable=True)
    tools.execute('chmod', {'path': 'hello.sh', 'mode': '750'})
    result = tools.execute('run_script', {'path': 'hello.sh', 'arguments': 'container'})
    assert 'Exit code: 0' in result and 'script:container' in result, result
    response = tools.execute('http_request', {
        'url': 'https://example.com/', 'method': 'GET', 'body': ''})
    assert 'HTTP 200' in response, response
    response = tools.execute('curl', {
        'url': 'https://example.com/', 'method': 'GET', 'body': ''})
    assert 'Curl exit code: 0' in response and 'HTTP/' in response and ' 200' in response, response
    readonly = Tools(root, [definition(name) for name in EXPECTED], writable=False)
    readonly_names = {schema['function']['name'] for schema in readonly.schemas}
    assert readonly_names == {'list_files', 'read_file', 'search_text',
                              'file_info', 'tree', 'sha256'}, readonly_names
    assert set(CATALOG) == EXPECTED, set(CATALOG)
    print('PASS: 25 operations; Bash, stdlib HTTP and real curl work in web container; action tools filtered in read-only mode')
finally:
    shutil.rmtree(root)
