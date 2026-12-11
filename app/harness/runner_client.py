"""HTTP client for the isolated script runner."""
import json
import os
import urllib.error
import urllib.request

from .script_runner import SCRIPT_TIMEOUT


class RunnerClient:
    def __init__(self, url, token, user_id):
        self.url, self.token, self.user_id = url.rstrip('/'), token, user_id

    def run(self, scope, path, arguments):
        payload = json.dumps({'user': self.user_id, 'scope': scope, 'path': path,
                              'arguments': arguments}).encode()
        request = urllib.request.Request(
            self.url + '/run', data=payload, method='POST',
            headers={'Content-Type': 'application/json', 'X-Runner-Token': self.token})
        try:
            with urllib.request.urlopen(request, timeout=SCRIPT_TIMEOUT + 15) as response:
                result = json.loads(response.read(65536))
        except urllib.error.HTTPError as exc:
            try:
                message = json.loads(exc.read(4096)).get('error', '')
            except (ValueError, UnicodeDecodeError):
                message = ''
            raise ValueError(f'Script runner rejected the request: {message or exc.code}') from exc
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise ValueError(f'Script runner is unavailable: {exc}') from exc
        if result.get('timed_out'):
            raise ValueError(f'Script exceeded the {SCRIPT_TIMEOUT:g}-second timeout. Output:\n{result.get("output", "")}')
        suffix = '\n… output truncated' if result.get('truncated') else ''
        return f'Exit code: {result.get("exit_code")}\n{result.get("output", "")}{suffix}'


def runner_from_env(user_id):
    url = os.environ.get('RUNNER_URL')
    if not url:
        return None
    token = os.environ.get('RUNNER_TOKEN')
    if not token:
        raise ValueError('RUNNER_TOKEN is required when RUNNER_URL is set')
    return RunnerClient(url, token, user_id)
