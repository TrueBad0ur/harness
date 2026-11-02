"""Durable human approval gate for side-effecting tool calls."""
import re
import urllib.parse


def http_domain(url):
    parsed = urllib.parse.urlsplit(url)
    host = (parsed.hostname or '').lower().rstrip('.')
    if parsed.scheme not in {'http', 'https'} or not re.fullmatch(r'[a-z0-9.-]{1,253}', host):
        raise ValueError('Permanent domain approval requires a valid HTTP URL')
    return host


class ApprovalModule:
    name = 'approvals'

    def __init__(self, store, job, config):
        self.store, self.job, self.config = store, job, config

    @staticmethod
    def validate(value):
        keys = {'enabled', 'always_allow_http_domains'}
        if not isinstance(value, dict) or set(value) != keys or type(value['enabled']) is not bool:
            raise ValueError('modules.approvals has invalid fields')
        domains = value['always_allow_http_domains']
        if not isinstance(domains, list) or len(domains) > 32:
            raise ValueError('Always-approved HTTP domains must contain at most 32 entries')
        normalized = []
        for domain in domains:
            if not isinstance(domain, str) or not re.fullmatch(r'[a-zA-Z0-9.-]{1,253}', domain):
                raise ValueError('Always-approved HTTP entries must be domain names')
            domain = domain.lower().rstrip('.')
            if domain not in normalized:
                normalized.append(domain)
        return {'enabled': value['enabled'], 'always_allow_http_domains': normalized}

    def before_tool(self, context):
        if not context['writes']:
            return {'action': 'allow'}
        approval = self.store.approval_for_call(self.job['id'], context['call']['id'])
        if approval is not None:
            if approval['status'] == 'approved':
                return {'action': 'allow', 'approval_id': approval['id']}
            return {'action': 'deny', 'approval_id': approval['id'], 'reason': 'Tool call denied by user'}
        if context['handler'] == 'http_request':
            domain = http_domain(context['arguments'].get('url', ''))
            if domain in self.config.get('always_allow_http_domains', []):
                return {'action': 'allow', 'approval_scope': 'domain', 'approval_domain': domain}
        return {'action': 'pause', 'reason': 'This tool can change data or access an external system.'}

    def after_tool(self, context, result):
        return result
