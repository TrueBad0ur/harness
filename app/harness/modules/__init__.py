"""Registry for removable harness runtime modules."""
from .approvals import ApprovalModule
from .analytics import AnalyticsModule
from .base import ModulePipeline
from .firewall import FirewallModule


MODULE_TYPES = {
    'firewall': FirewallModule,
    'approvals': ApprovalModule,
    'analytics': AnalyticsModule,
}


def default_module_config():
    return {
        'firewall': {
            'enabled': True, 'http_allowlist': [], 'block_private_networks': True,
            'redact_secrets': True, 'detect_prompt_injection': True,
            'max_tool_calls': 20, 'max_http_requests': 3, 'max_script_runs': 2,
        },
        'approvals': {'enabled': True, 'always_allow_http_domains': [], 'always_allow_actions': []},
        'analytics': {'enabled': True},
    }


def validate_module_config(value):
    if not isinstance(value, dict) or set(value) != set(MODULE_TYPES):
        raise ValueError('modules must configure every registered harness module')
    result = {}
    for name, module_type in MODULE_TYPES.items():
        result[name] = module_type.validate(value[name])
    return result


def build_modules(store, job):
    configured = job['config'].get('modules') or default_module_config()
    modules = [module_type(store, job, configured[name])
               for name, module_type in MODULE_TYPES.items()
               if configured.get(name, {}).get('enabled')]
    return ModulePipeline(modules)
