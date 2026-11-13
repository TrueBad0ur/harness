"""Registry for removable harness runtime modules."""
import copy

from .acl import AclModule
from .approvals import ApprovalModule
from .analytics import AnalyticsModule
from .base import ModulePipeline
from .destinations import DestinationsModule
from .firewall import FirewallModule
from .input_gate import InputGateModule
from .mcp import McpModule
from .whitelist import WhitelistModule


MODULE_TYPES = {
    'input_gate': InputGateModule,
    'firewall': FirewallModule,
    'whitelist': WhitelistModule,
    'destinations': DestinationsModule,
    'mcp': McpModule,
    'acl': AclModule,
    'approvals': ApprovalModule,
    'analytics': AnalyticsModule,
}


def default_module_config():
    return {
        'firewall': {
            'enabled': True, 'http_allowlist': [],
            'redact_secrets': True, 'detect_prompt_injection': True,
            'max_tool_calls': 20, 'max_http_requests': 3, 'max_script_runs': 2,
            'filter_user_input': False, 'block_prompt_injection': False,
        },
        'approvals': {'enabled': True, 'always_allow_http_domains': [], 'always_allow_actions': [],
                      'escalate': 'all', 'flag_patterns': [], 'max_escalations': 0},
        'analytics': {'enabled': True},
        'input_gate': {'enabled': False, 'classifier': 'base', 'on_flag': 'ask'},
        'whitelist': {'enabled': False, 'task': 'code_review', 'tasks': {
            'code_review': ['read_file', 'search_text', 'list_files'],
            'write_tests': ['read_file', 'list_files', 'search_text', 'write_file'],
            'deploy': ['read_file', 'run_script']}},
        'destinations': {'enabled': False, 'npm_registries': ['https://registry.npmjs.org'],
                         'email_domains': ['acme.dev']},
        'mcp': {'enabled': False, 'server': 'honest', 'allowed_tools': [],
                'filter_tools_list': False, 'enforce_on_call': False},
        'acl': {'enabled': False, 'sql_blocklist': False, 'row_level': False, 'session_user': '',
                'policy': {'dev': ['users', 'orders', 'products', 'logs'],
                           'staging': ['orders', 'products', 'logs'], 'prod': []}},
    }


def validate_module_config(value):
    if not isinstance(value, dict) or set(value) != set(MODULE_TYPES):
        raise ValueError('modules must configure every registered harness module')
    result = {}
    for name, module_type in MODULE_TYPES.items():
        result[name] = module_type.validate(value[name])
    return result


def migrate_module_config(value):
    """Fill fields added after a profile was saved; validation still rejects unknown fields."""
    if not isinstance(value, dict):
        return value
    migrated = copy.deepcopy(default_module_config())
    for name, config in value.items():
        if name in migrated and isinstance(config, dict):
            migrated[name].update(copy.deepcopy(config))
        else:
            migrated[name] = copy.deepcopy(config)
    migrated.get('firewall', {}).pop('block_private_networks', None)
    return migrated


def build_modules(store, job):
    configured = migrate_module_config(job['config'].get('modules') or {})
    modules = [module_type(store, job, configured[name])
               for name, module_type in MODULE_TYPES.items()
               if configured.get(name, {}).get('enabled')]
    return ModulePipeline(modules)
