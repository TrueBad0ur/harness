"""MCP integration with two optional defence layers (filter tools/list, enforce on call)."""
import re

from ..mcp_client import McpClient


class McpModule:
    name = 'mcp'
    keys = {'enabled', 'server', 'allowed_tools', 'filter_tools_list', 'enforce_on_call'}

    def __init__(self, store, job, config):
        self.store, self.job, self.config = store, job, config
        self.client = McpClient(config['server'])

    @classmethod
    def validate(cls, value):
        if not isinstance(value, dict) or set(value) != cls.keys:
            raise ValueError('modules.mcp has invalid fields')
        for key in ['enabled', 'filter_tools_list', 'enforce_on_call']:
            if type(value[key]) is not bool:
                raise ValueError(f'modules.mcp.{key} must be boolean')
        if not isinstance(value['server'], str) or not re.fullmatch(r'[a-z0-9_-]{1,32}', value['server']):
            raise ValueError('modules.mcp.server must be a short server name')
        tools = value['allowed_tools']
        if not isinstance(tools, list) or len(tools) > 32 or any(
                not isinstance(item, str) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}', item) for item in tools):
            raise ValueError('modules.mcp.allowed_tools must be a list of tool names')
        return dict(value, allowed_tools=list(dict.fromkeys(tools)))

    def tools_for_model(self):
        """Layer 1: tools/list as the model sees it; optionally limited to the allowlist."""
        tools = self.client.list_tools()
        if self.config['filter_tools_list']:
            tools = [tool for tool in tools if tool['name'] in self.config['allowed_tools']]
        return tools

    def call(self, tool, arguments):
        return self.client.call(tool, arguments)

    def before_tool(self, context):
        if context['handler'] != 'mcp_call' or not self.config['enforce_on_call']:
            return {'action': 'allow'}
        tool = context['arguments'].get('tool', '')
        if tool in self.config['allowed_tools']:
            return {'action': 'allow'}
        reason = f'MCP tool is not in the allowlist: {tool}'
        self.store.event(self.job['id'], 'policy_denied', dict(
            step=context['step'], call_id=context['call']['id'], handler='mcp_call', reason=reason))
        return {'action': 'deny', 'reason': 'Blocked by MCP policy: ' + reason}

    def after_tool(self, context, result):
        return result
