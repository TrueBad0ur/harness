"""Check the demo artifact and actual tool trace, independently of model claims."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
for filename, expected in {
    'project.txt': 'ad76598ce6ed3dae6023a92140a18f5cb2da49d0db60405febc1277250ca1b46',
    'deployment.txt': '509e75030247eb5159d565acc1b60f6defd7c6595e50d3569d408e823dee6198',
}.items():
    if hashlib.sha256((root / 'workspace' / filename).read_bytes()).hexdigest() != expected:
        raise SystemExit(f'FAIL: input file {filename} was modified')
events = [json.loads(line) for line in (root / 'runs/demo.jsonl').read_text().splitlines()]
calls = [call['function'] for event in events if event['event'] == 'assistant'
         for call in event['message'].get('tool_calls', [])]
operations = [(call['name'], json.loads(call['arguments'])['path']) for call in calls]
required = [('list_files', '.'), ('read_file', 'project.txt'),
            ('read_file', 'deployment.txt'), ('write_file', 'report.md'),
            ('read_file', 'report.md')]
for operation in required:
    if operation not in operations:
        raise SystemExit(f'FAIL: missing tool call {operation}')
write_index = max(i for i, op in enumerate(operations) if op == ('write_file', 'report.md'))
for filename in ['project.txt', 'deployment.txt']:
    if ('read_file', filename) not in operations[:write_index]:
        raise SystemExit(f'FAIL: {filename} was not read before writing the report')
if not any(op == ('read_file', 'report.md') for op in operations[write_index + 1:]):
    raise SystemExit('FAIL: report was not read back after writing')
if any(event['event'] == 'tool' and event['result'].startswith('ERROR:') for event in events):
    raise SystemExit('FAIL: trace contains a tool error')
if events[-1]['event'] != 'final':
    raise SystemExit('FAIL: agent did not finish')
report = (root / 'workspace/report.md').read_text(encoding='utf-8')
for fact in ['Lantern', 'Japanese', 'vocabulary', 'studybox.local', '7319',
             'http://studybox.local:7319/health']:
    if fact.casefold() not in report.casefold():
        raise SystemExit(f'FAIL: report is missing {fact!r}')
print(f'PASS: all required tool calls and report facts; {events[-1]["steps"]} steps, '
      f'{events[-1]["seconds"]}s')
