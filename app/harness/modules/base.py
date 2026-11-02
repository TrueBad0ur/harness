"""Small hook pipeline shared by optional harness modules."""


class ModulePipeline:
    def __init__(self, modules):
        self.modules = modules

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

    def notify(self, hook, context):
        for module in self.modules:
            callback = getattr(module, hook, None)
            if callback:
                callback(context)
