from __future__ import annotations

from pathlib import Path

from botocore.config import Config
from composed_configuration import (
    ComposedConfiguration,
    ConfigMixin,
    DevelopmentBaseConfiguration,
    HerokuProductionBaseConfiguration,
    ProductionBaseConfiguration,
    TestingBaseConfiguration,
)
from configurations import values


class StadeMixin(ConfigMixin):
    WSGI_APPLICATION = 'stade.wsgi.application'
    ROOT_URLCONF = 'stade.urls'

    BASE_DIR = Path(__file__).resolve(strict=True).parent.parent

    @staticmethod
    def mutate_configuration(configuration: ComposedConfiguration) -> None:
        # Install local apps first, to ensure any overridden resources are found first
        configuration.INSTALLED_APPS = [
            'stade.core.apps.CoreConfig',
            'stade.tracker.apps.TrackerConfig',
            # jazzmin overrides django.contrib.admin templates
            # jazzmin is broken as of Django 3.2, see https://github.com/farridav/django-jazzmin/issues/281  # noqa
            # 'jazzmin',
        ] + configuration.INSTALLED_APPS

        # Install additional apps
        configuration.INSTALLED_APPS += [
            'import_export',
            'markdownify',
            'rules.apps.AutodiscoverRulesConfig',
            's3_file_field',
        ]

        configuration.AUTHENTICATION_BACKENDS.insert(0, 'rules.permissions.ObjectPermissionBackend')

        # The leaderboard pages are large and highly repetitive, so compression shrinks them by
        # an order of magnitude. Following cookiecutter-resonant, GZipMiddleware goes directly
        # after WhiteNoiseMiddleware (WhiteNoise compresses static files itself), and the Debug
        # Toolbar must come after any middleware that encodes the response's content.
        gzip_middleware = 'django.middleware.gzip.GZipMiddleware'
        configuration.MIDDLEWARE.insert(
            configuration.MIDDLEWARE.index('whitenoise.middleware.WhiteNoiseMiddleware') + 1,
            gzip_middleware,
        )
        debug_toolbar_middleware = 'debug_toolbar.middleware.DebugToolbarMiddleware'
        if debug_toolbar_middleware in configuration.MIDDLEWARE:
            configuration.MIDDLEWARE.remove(debug_toolbar_middleware)
            configuration.MIDDLEWARE.insert(
                configuration.MIDDLEWARE.index(gzip_middleware) + 1, debug_toolbar_middleware
            )

    JAZZMIN_SETTINGS = {'related_modal_active': True}
    SHELL_PLUS_IMPORTS = ['from stade.core.tasks import *']

    TIME_ZONE = 'America/New_York'

    # Celery
    # TODO: concurrency could be increased for non-memory intensive tasks
    CELERY_WORKER_CONCURRENCY = 1

    MARKDOWNIFY_BLEACH = False

    STADE_MAILCHIMP_API_URL = 'https://us17.api.mailchimp.com/'
    STADE_MAILCHIMP_API_KEY = values.SecretValue()
    STADE_MAILCHIMP_LIST_ID = 'aa0e7aa1b1'

    # TODO: is this needed?
    ACCOUNT_FORMS = {
        'signup': 'stade.core.forms.CustomSignupForm',
        'reset_password_from_key': 'stade.core.forms.CustomResetPasswordKeyForm',
    }


class DevelopmentConfiguration(StadeMixin, DevelopmentBaseConfiguration):
    # Not required
    STADE_MAILCHIMP_API_KEY = values.Value()
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.dummy.DummyCache',
        }
    }


class TestingConfiguration(StadeMixin, TestingBaseConfiguration):
    STADE_MAILCHIMP_API_KEY = None


class ProductionConfiguration(StadeMixin, ProductionBaseConfiguration):
    # TODO: What about this?
    EMAIL_TIMEOUT = 10


class HerokuProductionConfiguration(StadeMixin, HerokuProductionBaseConfiguration):
    # TODO: What about this?
    EMAIL_TIMEOUT = 10
    CACHES = {
        'default': {
            'BACKEND': 'django.core.cache.backends.db.DatabaseCache',
            'LOCATION': 'cache',
        }
    }

    SENTRY_TRACES_SAMPLE_RATE = 0.01  # sample 1% of requests for performance monitoring

    @staticmethod
    def mutate_configuration(configuration: ComposedConfiguration) -> None:
        configuration.AWS_S3_CLIENT_CONFIG = Config(
            connect_timeout=3,
            read_timeout=10,
            retries={'max_attempts': 5},
            signature_version=configuration.AWS_S3_SIGNATURE_VERSION,
        )
