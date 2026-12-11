import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))


def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts' / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SeedLabsTest(unittest.TestCase):
    def test_wait_job_returns_a_finished_job(self):
        seed = load_script('harness_seed_labs', 'seed_labs.py')

        class Api:
            @staticmethod
            def call(_method, _path, _body=None):
                return {'jobs': [{'status': 'complete', 'approvals': []}]}

        job = seed.wait_job(Api(), 'session', [])
        self.assertEqual(job['status'], 'complete')


if __name__ == '__main__':
    unittest.main()
