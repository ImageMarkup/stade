from django.apps import AppConfig
from sentry_sdk.integrations.logging import ignore_logger


class CoreConfig(AppConfig):
    name = 'stade.core'
    verbose_name = 'Stade: Core'

    def ready(self):
        # CSRF rejections are almost entirely bots and scanners, so don't report them to Sentry
        ignore_logger('django.security.csrf')
