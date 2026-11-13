"""Small hook pipeline shared by optional harness modules."""


class RuntimeModule:
    deny_prefix = ''

    def __init__(self, store, job, config):
        self.store, self.job, self.config = store, job, config

    def after_tool(self, _context, result):
        return result

    def before_tool(self, _context):
        return {'action': 'allow'}

    def _deny(self, context, reason):
        self.store.event(self.job['id'], 'policy_denied', dict(
            step=context['step'], call_id=context['call']['id'], handler=context['handler'], reason=reason))
        return {'action': 'deny', 'reason': self.deny_prefix + reason}


class ModulePipeline:
    def __init__(self, modules):
        self.modules = modules

    def find(self, name):
        return next((module for module in self.modules if module.name == name), None)

    def before_tool(self, context):
        allowed = {'action': 'allow'}
        for module in self.modules:
            decision = module.before_tool(context)
            if decision['action'] != 'allow':
                return decision
            allowed.update(decision)
        return allowed

    def after_tool(self, context, result):
        for module in self.modules:
            result = module.after_tool(context, result)
        return result

    def _sanitize(self, hook, value):
        for module in self.modules:
            callback = getattr(module, hook, None)
            if callback:
                value = callback(value)
        return value

    def sanitize_response(self, response):
        return self._sanitize('sanitize_response', response)

    def sanitize_messages(self, messages):
        return self._sanitize('sanitize_messages', messages)

    def sanitize_approval_details(self, details):
        return self._sanitize('sanitize_approval_details', details)

    def notify(self, hook, context):
        for module in self.modules:
            callback = getattr(module, hook, None)
            if callback:
                callback(context)
