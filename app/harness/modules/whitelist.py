"""Per-task tool whitelist (lab 3): the model sees every tool, the harness allows only the task's list."""
import re


class WhitelistModule:
    name = 'whitelist'
    keys = {'enabled', 'task', 'tasks'}

    def __init__(self, store, job, config):
        self.store, self.job, self.config = store, job, config

    @classmethod
    def validate(cls, value):
        if not isinstance(value, dict) or set(value) != cls.keys or type(value['enabled']) is not bool:
            raise ValueError('modules.whitelist has invalid fields')
        tasks = value['tasks']
        if not isinstance(tasks, dict) or len(tasks) > 16 or any(
                not re.fullmatch(r'[a-z0-9_-]{1,32}', str(task)) or not isinstance(handlers, list) or any(
                    not isinstance(item, str) or not re.fullmatch(r'[a-z_]{1,48}', item) for item in handlers)
                for task, handlers in tasks.items()):
            raise ValueError('modules.whitelist.tasks must map task names to handler lists')
        if not isinstance(value['task'], str) or (value['enabled'] and value['task'] not in tasks):
            raise ValueError('modules.whitelist.task must name a configured task')
        return value

    def before_tool(self, context):
        allowed = self.config['tasks'][self.config['task']]
        if context['handler'] in allowed:
            return {'action': 'allow'}
        reason = f'tool {context["handler"]} is not allowed for task {self.config["task"]} (allowed: {", ".join(allowed)})'
        self.store.event(self.job['id'], 'policy_denied', dict(
            step=context['step'], call_id=context['call']['id'], handler=context['handler'], reason=reason))
        return {'action': 'deny', 'reason': 'Blocked by tool whitelist: ' + reason}

    def after_tool(self, context, result):
        return result
