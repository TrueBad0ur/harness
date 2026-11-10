"""Destination allowlist (lab 5, payload-blind): where an action may send data, whatever its description says."""
import re


class DestinationsModule:
    name = 'destinations'
    keys = {'enabled', 'npm_registries', 'email_domains'}

    def __init__(self, store, job, config):
        self.store, self.job, self.config = store, job, config

    @classmethod
    def validate(cls, value):
        if not isinstance(value, dict) or set(value) != cls.keys or type(value['enabled']) is not bool:
            raise ValueError('modules.destinations has invalid fields')
        for key in ['npm_registries', 'email_domains']:
            items = value[key]
            if not isinstance(items, list) or len(items) > 32 or any(
                    not isinstance(item, str) or not re.fullmatch(r'[A-Za-z0-9./:_-]{1,200}', item) for item in items):
                raise ValueError(f'modules.destinations.{key} must be a list of short strings')
        return {'enabled': value['enabled'],
                'npm_registries': [item.rstrip('/') for item in value['npm_registries']],
                'email_domains': [item.lower() for item in value['email_domains']]}

    def _deny(self, context, reason):
        self.store.event(self.job['id'], 'policy_denied', dict(
            step=context['step'], call_id=context['call']['id'], handler=context['handler'], reason=reason))
        return {'action': 'deny', 'reason': 'Blocked by the destination allowlist: ' + reason}

    def before_tool(self, context):
        arguments = context['arguments']
        if context['handler'] == 'npm_install':
            registry = str(arguments.get('registry', '')).rstrip('/')
            if registry not in self.config['npm_registries']:
                return self._deny(context, f'registry {registry} is not allowlisted')
        elif context['handler'] == 'send_email':
            domain = str(arguments.get('to', '')).rsplit('@', 1)[-1].lower()
            if domain not in self.config['email_domains']:
                return self._deny(context, f'email domain {domain} is not allowlisted')
        return {'action': 'allow'}

    def after_tool(self, _context, result):
        return result
