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
            'ornith-9b\tornith-1.0-9b-Q4_K_M.gguf',
            '2b\tQwen3.5-2B-Q4_K_M.gguf',
            '0.8b\tQwen3.5-0.8B-Q4_K_M.gguf',
        ])

    def test_compose_exposes_public_model_settings(self):
        compose = (ROOT / 'docker-compose.yml').read_text()
        self.assertIn('${WEB_BIND_ADDRESS:-127.0.0.1}:${WEB_PORT:-18081}:18081', compose)
        self.assertIn('/models/${MODEL_FILE:-Qwen3.5-9B-Q4_K_M.gguf}', compose)
        self.assertIn('${GPU_DEVICE:-Vulkan0}', compose)
        self.assertIn('MODEL_ID: ${MODEL_ID:-local-agent}', compose)

    def test_compose_isolates_model_network_and_hardens_temporary_filesystems(self):
        compose = (ROOT / 'docker-compose.yml').read_text(encoding='utf-8')
        dockerfile = (ROOT / 'app' / 'Dockerfile').read_text(encoding='utf-8')
        self.assertIn('ALLOWED_HOSTS:', compose)
        self.assertIn('model_internal:', compose)
        self.assertIn('internal: true', compose)
        self.assertIn('model-api:', compose)
        self.assertIn('harness.model_proxy', compose)
        self.assertIn('noexec,nosuid,nodev', compose)
        self.assertIn('slim-trixie@sha256:', dockerfile)
        self.assertIn('AS proxy', dockerfile)
        self.assertIn('target: proxy', compose)
        self.assertRegex(dockerfile, r'curl=\d[\w.+~-]*\s+libcurl4t64=\d[\w.+~-]*')

    def test_cpu_override_removes_gpu_devices(self):
        override = (ROOT / 'docker-compose.cpu.yml').read_text(encoding='utf-8')
        self.assertIn('devices: !reset []', override)
        self.assertNotIn('--device', override)
        self.assertIn('llama.cpp@sha256:', override)
        self.assertIn('GPU_DEVICE: CPU', override)

    def test_web_uses_public_dns_instead_of_host_fake_ip_dns(self):
        compose = (ROOT / 'docker-compose.yml').read_text(encoding='utf-8')
        web = compose.split('  model:', 1)[0]
        self.assertIn('dns:', web)
        self.assertIn('- 1.1.1.1', web)
        self.assertIn('- 8.8.8.8', web)

    def test_readmes_document_current_internals_firewall_and_browser_check(self):
        english = (ROOT / 'README.md').read_text(encoding='utf-8')
        russian = (ROOT / 'README.ru.md').read_text(encoding='utf-8')
        for readme in (english, russian):
            self.assertIn('14-stage' if readme is english else '14-этап', readme)
            self.assertIn('read_file', readme)
            self.assertIn('search_text', readme)
            self.assertIn('tree', readme)
            self.assertIn('file_info', readme)
            self.assertIn('append_file', readme)
            self.assertIn('query_db', readme)
            self.assertIn('mcp_call', readme)
            self.assertIn('scripts/check_browser.py', readme)
            self.assertIn('Playwright', readme)
        self.assertIn('Quick start initializes', english)
        self.assertIn('Quick start создаёт', russian)

    def test_security_notes_cover_both_model_images_and_scan_scope(self):
        security = (ROOT / 'SECURITY.md').read_text(encoding='utf-8')
        gpu = (ROOT / 'docker-compose.yml').read_text(encoding='utf-8')
        cpu = (ROOT / 'docker-compose.cpu.yml').read_text(encoding='utf-8')
        for digest in [gpu.split('llama.cpp@sha256:', 1)[1].splitlines()[0],
                       cpu.split('llama.cpp@sha256:', 1)[1].splitlines()[0]]:
            self.assertIn(digest, security)
        self.assertIn('CPU image was not included', security)

    def test_sync_includes_documentation_assets(self):
        sync = (ROOT / 'scripts' / 'sync.sh').read_text(encoding='utf-8')
        self.assertIn('app mcp-server tests examples docs scripts', sync)

    def test_mcp_runtime_is_minimal_and_non_root(self):
        dockerfile = (ROOT / 'mcp-server' / 'app' / 'Dockerfile').read_text(encoding='utf-8')
        server = (ROOT / 'mcp-server' / 'app' / 'server.py').read_text(encoding='utf-8')
        requirements = (ROOT / 'mcp-server' / 'app' / 'requirements.txt').read_text(encoding='utf-8')
        self.assertIn('USER 1000:1000', dockerfile)
        self.assertNotIn('reload=True', server)
        self.assertNotIn("@app.get('/sse')", server)
        self.assertNotIn('pytz', requirements)
        self.assertNotIn('mcp==', requirements)
        self.assertGreater(len(requirements.splitlines()), 2)
        self.assertIn('--hash=sha256:', requirements)
        self.assertIn('--require-hashes', dockerfile)
        self.assertIn('pip uninstall --yes pip', dockerfile)
        self.assertGreaterEqual(dockerfile.count('FROM python:3.15.2-slim-trixie'), 2)

    def test_compose_does_not_put_web_on_the_mcp_network(self):
        compose = (ROOT / 'docker-compose.yml').read_text(encoding='utf-8')
        web = compose.split('  model:', 1)[0]
        self.assertNotIn('- mcp_internal', web)
        self.assertIn('mcp-honest-proxy:', compose)


if __name__ == '__main__':
    unittest.main()
