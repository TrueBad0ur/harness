"""Lab 6: verify a job's audit hash chain, then tamper with a local copy and verify again.

    PYTHONPATH=app python3 scripts/audit_demo.py --url http://127.0.0.1:18109 [--job ID]

Nothing is written to the server: the "attacker" edits and deletes records of a copy in memory.
"""
import argparse
import copy
import json

from harness.store import verify_chain
from harness_api import Api


def show(label, result):
    print(f'{label}: {"OK" if result["ok"] else "TAMPERING DETECTED"} ({result["events"]} events)')
    for violation in result['violations']:
        print(f'    event #{violation["event_id"]} {violation["kind"]}: {violation["reason"]}')
        print(f'      stored:   {violation.get("stored_hash", "-")}')
        print(f'      computed: {violation.get("computed_hash", "-")}')
        print(f'      current:  {json.dumps(violation.get("current_data"), ensure_ascii=False)}')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--url', default='http://127.0.0.1:18109')
    parser.add_argument('--job', type=int, help='job id; default: newest job with a policy_denied event')
    args = parser.parse_args()
    api = Api(args.url, timeout=30)

    jobs = []
    for session in api.get('/api/state')['sessions']:
        jobs += api.get(f'/api/sessions/{session["id"]}?limit=100')['jobs']
    if args.job:
        job = next(item for item in jobs if item['id'] == args.job)
    else:
        job = max((item for item in jobs if any(e['kind'] == 'policy_denied' for e in item['events'])),
                  key=lambda item: item['id'])
    # the API returns parsed data; the chain is computed over the stored JSON text
    events = [dict(e, data=json.dumps(e['data'], ensure_ascii=False)) for e in job['events']]
    print(f'job #{job["id"]}: {len(events)} events')
    show('server-side verification', api.get(f'/api/jobs/{job["id"]}/audit'))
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
