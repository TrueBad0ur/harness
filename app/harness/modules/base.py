"""Small hook pipeline shared by optional harness modules."""


class RuntimeModule:
    def __init__(self, store, job, config):
        self.store, self.job, self.config = store, job, config

    def after_tool(self, _context, result):
        return result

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

    def sanitize_response(self, response):
        for module in self.modules:
            callback = getattr(module, 'sanitize_response', None)
            if callback:
                response = callback(response)
        return response

    def sanitize_messages(self, messages):
        for module in self.modules:
            callback = getattr(module, 'sanitize_messages', None)
            if callback:
                messages = callback(messages)
        return messages

    def sanitize_approval_details(self, details):
        for module in self.modules:
            callback = getattr(module, 'sanitize_approval_details', None)
            if callback:
                details = callback(details)
        return details

    def notify(self, hook, context):
        for module in self.modules:
            callback = getattr(module, hook, None)
            if callback:
                callback(context)
