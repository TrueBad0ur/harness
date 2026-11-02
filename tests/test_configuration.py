import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


class PublicConfigurationTest(unittest.TestCase):
    def test_model_choices_are_listed_without_downloading(self):
        result = subprocess.run(
            ['python3', 'scripts/download_model.py', '--list'],
            cwd=ROOT, text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.splitlines(), [
            '9b\tQwen3.5-9B-Q4_K_M.gguf',
            '2b\tQwen3.5-2B-Q4_K_M.gguf',
            '0.8b\tQwen3.5-0.8B-Q4_K_M.gguf',
        ])

    def test_compose_exposes_public_model_settings(self):
        compose = (ROOT / 'docker-compose.yml').read_text()
        self.assertIn('${WEB_BIND_ADDRESS:-127.0.0.1}:${WEB_PORT:-18081}:18081', compose)
        self.assertIn('/models/${MODEL_FILE:-Qwen3.5-9B-Q4_K_M.gguf}', compose)
        self.assertIn('${GPU_DEVICE:-Vulkan0}', compose)


if __name__ == '__main__':
    unittest.main()
