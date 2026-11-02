"""Detailed timing, token and tool telemetry for each chat job."""


class AnalyticsModule:
    name = 'analytics'

    def __init__(self, store, job, config):
        self.store, self.job, self.config = store, job, config

    @staticmethod
    def validate(value):
        if not isinstance(value, dict) or set(value) != {'enabled'} or type(value['enabled']) is not bool:
            raise ValueError('modules.analytics must contain an enabled boolean')
        return {'enabled': value['enabled']}

    def before_tool(self, _context):
        return {'action': 'allow'}

    def after_tool(self, _context, result):
        return result

    def model_metrics(self, context):
        self.store.event(self.job['id'], 'model_metrics', context)

    def tool_finished(self, context):
        self.store.event(self.job['id'], 'tool_metrics', context)
