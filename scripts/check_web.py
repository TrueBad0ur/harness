"""Run one live web/API check at a time on the server (stdlib only)."""
import argparse
import json
import os
import time
import urllib.error
import uuid
from pathlib import Path

from harness_api import Api

ROOT = Path(__file__).resolve().parent.parent
BASE = os.environ.get('HARNESS_URL', 'http://127.0.0.1:18109').rstrip('/') + '/api/'
CLIENT = Api(BASE, timeout=10)


def api(path, body=None):
    return CLIENT.call('POST' if body is not None else 'GET', path, body)


def wait(session_id, job_id):
    for _ in range(300):
        job = next(j for j in api('sessions/' + session_id)['jobs'] if j['id'] == job_id)
        if job['status'] not in ['queued', 'running']:
            return job
        time.sleep(0.2)
    raise AssertionError('Job did not finish in 60 seconds')


def profile(name):
    config = api('state')['profiles'][0]['config']
    config.update(name=name, temperature=0, max_tokens=256)
    return config


def session(config, mode='chat'):
    p = api('profiles', {'config': config})
    return api('sessions', {'mode': mode, 'profile_id': p['id']})


def submit(s, text):
    return api(f'sessions/{s["id"]}/messages', {'content': text})


def answer(job):
    assert job['status'] == 'complete', job
    return '\n'.join(e['data']['message'].get('content') or '' for e in job['events'] if e['kind'] == 'assistant')


def history():
    s = session(profile('Check · memory'))
    word = 'MAPLE_' + uuid.uuid4().hex[:8]
    first = submit(s, f'Remember my codeword: {word}. Reply only OK.')
    answer(wait(s['id'], first['id']))
    second = submit(s, 'What is my codeword? Reply with the exact codeword only.')
    assert word in answer(wait(s['id'], second['id']))
    assert len(api('sessions/' + s['id'])['session']['messages']) == 4
    (ROOT / 'runs').mkdir(exist_ok=True)
    (ROOT / 'runs/web-history-check.json').write_text(json.dumps(dict(session_id=s['id'], word=word)))
    print('PASS: two-turn conversation retained a random codeword; state saved for restart check')


def resume():
    saved = json.loads((ROOT / 'runs/web-history-check.json').read_text())
    s = {'id': saved['session_id']}
    job = submit(s, 'Repeat the codeword I asked you to remember, exactly.')
    assert saved['word'] in answer(wait(s['id'], job['id']))
    print('PASS: model recalled the codeword after web container restart')


def user_workspace():
    """Host path of the workspace the logged-in account actually sees."""
    user = api('state').get('user')
    if not user:
        return ROOT / 'workspace'
    return ROOT / 'workspace' / 'users' / user['id']


def tools():
    folder = user_workspace() / '_web_checks'
    folder.mkdir(exist_ok=True)
    word = 'CEDAR_' + uuid.uuid4().hex[:8]
    (folder / 'fact.txt').write_text('Project code: ' + word)
    config = profile('Check · scoped tool')
    config.update(writable=False, tools=[dict(name='open_note', handler='read_file',
        description='Read a note in the notes folder. Use this tool to read fact.txt.', scope='_web_checks', enabled=True)])
    s = session(config, 'agent')
    job = submit(s, 'Use open_note to read fact.txt. Then tell me the exact project code from the file and stop.')
    result = wait(s['id'], job['id'])
    assert word in answer(result)
    assert any(e['kind'] == 'tool_result' and e['data']['name'] == 'open_note' and word in e['data']['result'] for e in result['events'])
    config['tools'][0]['scope'] = '../'
    try:
        api('profiles', {'config': config})
    except urllib.error.HTTPError as exc:
        assert exc.code == 400
    else:
        raise AssertionError('Escaping scope was accepted')
    print('PASS: custom named tool executed inside its scope; escaping scope rejected')


def queue():
    config = profile('Check · queue')
    a, b = session(config), session(config)
    first = submit(a, 'List ten short English words, one per line.')
    second = submit(b, 'List ten short Russian words, one per line.')
    results = [wait(a['id'], first['id']), wait(b['id'], second['id'])]
    for result in results:
        answer(result)
    first_done = next(e['id'] for e in results[0]['events'] if e['kind'] == 'done')
    second_start = next(e['id'] for e in results[1]['events'] if e['kind'] == 'start')
    assert first_done < second_start
    print('PASS: second job started strictly after first job finished')


def cancel():
    config = profile('Check · cancellation')
    config['max_tokens'] = 2048
    s = session(config)
    job = submit(s, 'Count from 1 to 10000, writing every integer. Do not abbreviate or skip numbers.')
    for _ in range(100):
        current = api('sessions/' + s['id'])['jobs'][-1]
        if current['status'] == 'running':
            break
        time.sleep(0.05)
    else:
        raise AssertionError('Job never entered running state')
    api(f'jobs/{job["id"]}/cancel', {})
    assert wait(s['id'], job['id'])['status'] == 'cancelled'
    print('PASS: active streaming generation cancelled')


def http():
    config = profile('Check · curl firewall')
    config['modules']['firewall'].update(http_allowlist=['wttr.in'], max_http_requests=3)
    config['modules']['approvals']['always_allow_http_domains'] = []
    config['tools'] = [dict(name='fetch_url', handler='curl', scope='.', enabled=True,
                            description='Fetch an HTTP or HTTPS URL. Use method GET and an empty body.')]
    s = session(config, 'agent')
    job = submit(s, 'Call fetch_url exactly once with url https://wttr.in/?format=3 method GET and empty body. Then stop.')
    for _ in range(300):
        current = api('sessions/' + s['id'])['jobs'][-1]
        if current['status'] == 'waiting_approval':
            break
        if current['status'] not in ['queued', 'running']:
            raise AssertionError(current['status'])
        time.sleep(0.2)
    else:
        raise AssertionError('Approval was never requested')
    approval = next(a for a in current['approvals'] if a['status'] == 'pending')
    assert approval['handler'] == 'curl', approval
    api(f'approvals/{approval["id"]}', {'decision': 'approved'})
    result = wait(s['id'], job['id'])
    assert any(e['kind'] == 'tool_result' and 'Curl exit code: 0' in e['data']['result'] for e in result['events']), result['events']
    blocked = submit(s, 'Call fetch_url exactly once with url https://example.com/ method GET and empty body. Then stop.')
    result = wait(s['id'], blocked['id'])
    assert any(e['kind'] == 'policy_denied' and 'not allowlisted' in e['data']['reason'] for e in result['events']), result['events']
    print('PASS: curl needed approval, fetched an allowlisted host; non-allowlisted host denied by firewall')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('check', choices=['history', 'resume', 'tools', 'queue', 'cancel', 'http'])
    selected = parser.parse_args().check
    globals()[selected]()
