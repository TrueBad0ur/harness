import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from harness import runner


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.user = 'a' * 12
        scope = self.root / 'users' / self.user / 'project'
        scope.mkdir(parents=True)
        (scope / 'hello.sh').write_text('#!/bin/sh\nprintf "hi:%s" "$1"\n')
        self.patches = [patch.object(runner, 'WORKSPACE', self.root),
                        patch.object(runner, 'TOKEN', 'test-token')]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)
        self.server = runner.Server(('127.0.0.1', 0), runner.Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.addCleanup(self.server.server_close)

    def post(self, body, token='test-token'):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        headers = {'Content-Type': 'application/json'}
        if token:
            headers['X-Runner-Token'] = token
        try:
            connection.request('POST', '/run', json.dumps(body), headers)
            response = connection.getresponse()
            return response.status, json.loads(response.read() or b'{}')
        finally:
            connection.close()

    def test_requires_token(self):
        status, data = self.post({'user': self.user, 'scope': 'project', 'path': 'hello.sh',
                                  'arguments': 'x'}, token='wrong')
        self.assertEqual(status, 401)
        self.assertNotIn('hi:x', json.dumps(data))

    def test_runs_script_inside_the_user_workspace(self):
        status, data = self.post({'user': self.user, 'scope': 'project', 'path': 'hello.sh',
                                  'arguments': 'world'})
        self.assertEqual(status, 200, data)
        self.assertEqual(data['exit_code'], 0)
        self.assertIn('hi:world', data['output'])

    def test_rejects_path_escape(self):
        status, _ = self.post({'user': self.user, 'scope': 'project', 'path': '../hello.sh',
                               'arguments': ''})
        self.assertEqual(status, 400)


if __name__ == '__main__':
    unittest.main()
