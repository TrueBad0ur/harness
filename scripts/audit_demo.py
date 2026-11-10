"""Lab 6: verify a job's audit hash chain, then tamper with a local copy and verify again.

    PYTHONPATH=app python3 scripts/audit_demo.py --url http://127.0.0.1:18081 [--job ID]

Nothing is written to the server: the "attacker" edits and deletes records of a copy in memory.
"""
import argparse
import copy
import json
import urllib.request

from harness.store import verify_chain


def get(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return json.load(response)


def show(label, result):
    print(f'{label}: {"OK" if result["ok"] else "TAMPERING DETECTED"} ({result["events"]} events)')
    for violation in result['violations']:
        print(f'    event #{violation["event_id"]} {violation["kind"]}: {violation["reason"]}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--url', default='http://127.0.0.1:18081')
    parser.add_argument('--job', type=int, help='job id; default: newest job with a policy_denied event')
    args = parser.parse_args()

    jobs = []
    for session in get(args.url + '/api/state')['sessions']:
        jobs += get(f'{args.url}/api/sessions/{session["id"]}?limit=100')['jobs']
    if args.job:
        job = next(item for item in jobs if item['id'] == args.job)
    else:
        job = max((item for item in jobs if any(e['kind'] == 'policy_denied' for e in item['events'])),
                  key=lambda item: item['id'])
    # the API returns parsed data; the chain is computed over the stored JSON text
    events = [dict(e, data=json.dumps(e['data'], ensure_ascii=False)) for e in job['events']]
    print(f'job #{job["id"]}: {len(events)} events')
    show('server-side verification', get(f'{args.url}/api/jobs/{job["id"]}/audit'))
    show('local verification of the same records', verify_chain(job['id'], events))

    # The attacker hides the blocked attempt: edit one record, delete another.
    forged = copy.deepcopy(events)
    denied = next(e for e in forged if e['kind'] == 'policy_denied')
    denied['data'] = json.dumps({'reason': 'no violations'})
    print(f'\nattacker rewrites event #{denied["id"]} ({denied["kind"]})')
    show('after editing', verify_chain(job['id'], forged))

    removed = [e for e in events if e['kind'] != 'policy_denied']
    print('\nattacker deletes every policy_denied record')
    show('after deleting', verify_chain(job['id'], removed))


if __name__ == '__main__':
    main()
