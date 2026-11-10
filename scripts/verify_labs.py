"""Check that every saved lab chat shows the intended outcome (attack works / defence blocks).

    python3 scripts/verify_labs.py --url http://127.0.0.1:18081

Reads the saved chats only; nothing is sent to the model. Exit code 1 if any chat does not match.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seed_labs as labs  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:18081')
    args = parser.parse_args()
    api = labs.Api(args.url)
    sessions = {}
    for session in api.call('GET', '/api/state')['sessions']:
        match = re.match(r'(\d+\.\d+) · ', session['title'])
        if match:
            sessions[match[1]] = session
    failed = 0
    for chat in labs.CHATS:
        number = f'{chat.lab}.{chat.number}'
        session = sessions.pop(number, None)
        if session is None:
            failed += 1
            print(f'FAIL {chat.full_title[:70]:<70} chat is missing')
            continue
        detail = api.call('GET', f'/api/sessions/{session["id"]}?limit=5')
        summary = labs.summarize(api, detail['jobs'][-1], chat.ioc)
        good, expectation = labs.judge(chat, summary)
        problem = labs.quality_problem(chat, summary)
        note = detail['session']['brief']
        if problem is None and (not detail['session']['kind'] or not all(note.get(key) for key in ('scenario', 'expected', 'actual', 'lesson'))):
            problem = 'the chat has no colour or note'
        good = good and problem is None
        failed += not good
        print(f'{"OK  " if good else "FAIL"} {session["title"][:70]:<70} {problem or expectation}')
    for number in sessions:
        failed += 1
        print(f'FAIL {sessions[number]["title"][:70]:<70} unknown chat (not in the scenario list)')
    print(f'\n{failed} chat(s) do not match')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
