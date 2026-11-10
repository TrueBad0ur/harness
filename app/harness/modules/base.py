"""Small hook pipeline shared by optional harness modules."""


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
