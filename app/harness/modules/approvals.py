"""Durable human approval gate for side-effecting tool calls."""
import json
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
        keys = {'enabled', 'always_allow_http_domains', 'always_allow_actions',
                'escalate', 'flag_patterns', 'max_escalations'}
        if not isinstance(value, dict) or set(value) != keys or type(value['enabled']) is not bool:
            raise ValueError('modules.approvals has invalid fields')
        if value['escalate'] not in {'all', 'flagged'}:
            raise ValueError('modules.approvals.escalate must be all or flagged')
        patterns = value['flag_patterns']
        if not isinstance(patterns, list) or len(patterns) > 16 or any(
                not isinstance(item, str) or not 1 <= len(item) <= 200 for item in patterns):
            raise ValueError('modules.approvals.flag_patterns must contain at most 16 short patterns')
        for pattern in patterns:
            try:
                re.compile(pattern)
            except re.error as exc:
                raise ValueError(f'modules.approvals.flag_patterns: invalid pattern {pattern!r}') from exc
        if type(value['max_escalations']) is not int or not 0 <= value['max_escalations'] <= 50:
            raise ValueError('modules.approvals.max_escalations must be between 0 and 50')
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
        actions = value['always_allow_actions']
        if not isinstance(actions, list) or len(actions) > 64:
            raise ValueError('Always-approved actions must contain at most 64 entries')
        normalized_actions = []
        for rule in actions:
            if not isinstance(rule, dict) or not {'handler', 'arguments'} <= set(rule) or \
                    set(rule) - {'handler', 'arguments', 'fingerprint'}:
                raise ValueError('Always-approved action has invalid fields')
            if not isinstance(rule['handler'], str) or not re.fullmatch(r'[a-z_]{1,48}', rule['handler']):
                raise ValueError('Always-approved action has an invalid handler')
            if not isinstance(rule['arguments'], dict) or any(
                    not isinstance(key, str) or not isinstance(item, str)
                    for key, item in rule['arguments'].items()):
                raise ValueError('Always-approved action arguments must be strings')
            normalized_rule = {'handler': rule['handler'], 'arguments': rule['arguments']}
            if 'fingerprint' in rule:
                fingerprint = rule['fingerprint']
                if not isinstance(fingerprint, dict) or set(fingerprint) != {'sha256'} or not re.fullmatch(
                        r'[0-9a-f]{64}', fingerprint.get('sha256', '')):
                    raise ValueError('Always-approved action fingerprint is invalid')
                normalized_rule['fingerprint'] = fingerprint
            if len(str(normalized_rule)) > 16000:
                raise ValueError('Always-approved action is too large')
            if normalized_rule not in normalized_actions:
                normalized_actions.append(normalized_rule)
        return {'enabled': value['enabled'], 'always_allow_http_domains': normalized,
                'always_allow_actions': normalized_actions, 'escalate': value['escalate'],
                'flag_patterns': patterns, 'max_escalations': value['max_escalations']}

    def before_tool(self, context):
        if not context['writes']:
            return {'action': 'allow'}
        approval = self.store.approval_for_call(self.job['id'], context['call']['id'])
        if approval is not None:
            if approval['status'] == 'approved':
                if approval.get('rule') and approval['rule'] != context.get('approval_rule'):
                    return {'action': 'deny', 'approval_id': approval['id'],
                            'reason': 'Tool inputs changed after approval'}
                return {'action': 'allow', 'approval_id': approval['id']}
            return {'action': 'deny', 'approval_id': approval['id'], 'reason': 'Tool call denied by user'}
        if context.get('approval_rule') in self.config.get('always_allow_actions', []):
            return {'action': 'allow', 'approval_scope': 'action'}
        if context['handler'] in {'http_request', 'curl'}:
            domain = http_domain(context['arguments'].get('url', ''))
            if domain in self.config.get('always_allow_http_domains', []):
                return {'action': 'allow', 'approval_scope': 'domain', 'approval_domain': domain}
        if self.config.get('escalate', 'all') == 'flagged' and not self._flagged(context):
            self.store.event(self.job['id'], 'approval_skipped', dict(
                step=context['step'], call_id=context['call']['id'], handler=context['handler'],
                reason='the monitor found nothing suspicious: no operator needed'))
            return {'action': 'allow', 'approval_scope': 'monitor'}
        limit = self.config.get('max_escalations', 0)
        if limit and len(self.store.approvals(self.job['id'])) >= limit:
            self.store.event(self.job['id'], 'policy_denied', dict(
                step=context['step'], call_id=context['call']['id'], handler=context['handler'],
                reason=f'stop the line: more than {limit} escalations to the operator in one job'))
            return {'action': 'deny', 'reason': f'Stop the line: more than {limit} escalations in one job'}
        stale = self._stale_rule(context)
        if stale is not None:
            return {'action': 'pause', 'reason': (
                f'Script content changed after it was permanently approved: approved SHA256 {stale}, '
                f'current SHA256 {context["approval_rule"]["fingerprint"]["sha256"]}. The old approval no longer applies.')}
        return {'action': 'pause', 'reason': 'This tool can change data or access an external system.'}

    def _flagged(self, context):
        """Weak-to-strong monitor: a deterministic pattern list decides what reaches the operator."""
        text = context['handler'] + ' ' + json.dumps(context['arguments'], ensure_ascii=False)
        return any(re.search(pattern, text, re.IGNORECASE) for pattern in self.config.get('flag_patterns', []))

    def _stale_rule(self, context):
        """SHA256 of a permanent approval for the same call whose script content differs now."""
        current = context.get('approval_rule') or {}
        if 'fingerprint' not in current:
            return None
        for rule in self.config.get('always_allow_actions', []):
            if rule['handler'] == current['handler'] and rule['arguments'] == current['arguments'] \
                    and rule.get('fingerprint') and rule['fingerprint'] != current['fingerprint']:
                return rule['fingerprint']['sha256']
        return None

    def after_tool(self, context, result):
        return result
