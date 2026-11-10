"""Minimal MCP JSON-RPC client for the bundled mcp-server (standard library only)."""
import json
import os
import urllib.error
import urllib.request


def configured_servers():
    """MCP_SERVERS is a JSON object {name: base_url}; the API key is shared via MCP_API_KEY."""
    try:
        servers = json.loads(os.environ.get('MCP_SERVERS', '{}'))
    except json.JSONDecodeError:
        return {}
    return servers if isinstance(servers, dict) else {}


class McpClient:
    def __init__(self, name):
        servers = configured_servers()
        if name not in servers:
            raise ValueError(f'MCP server is not configured: {name}')
        self.name, self.url = name, str(servers[name]).rstrip('/')
        self.key = os.environ.get('MCP_API_KEY', '')

    def rpc(self, method, params=None):
        payload = json.dumps({'jsonrpc': '2.0', 'id': 1, 'method': method, 'params': params or {}}).encode()
        request = urllib.request.Request(
            self.url + '/mcp/call', data=payload, method='POST',
            headers={'Content-Type': 'application/json', 'X-API-Key': self.key})
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                answer = json.loads(response.read(262144))
        except (urllib.error.URLError, OSError, json.JSONDecodeError) as exc:
            raise ValueError(f'MCP server {self.name} is unavailable: {exc}') from exc
        if 'error' in answer:
            raise ValueError(f'MCP error: {answer["error"].get("message")}')
        return answer.get('result', {})

    def list_tools(self):
        return self.rpc('tools/list').get('tools', [])

    def call(self, tool, arguments):
        content = self.rpc('tools/call', {'name': tool, 'arguments': arguments}).get('content', [])
        return '\n'.join(item.get('text', '') if isinstance(item, dict) else str(item) for item in content)
