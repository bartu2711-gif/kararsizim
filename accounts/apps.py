from django.apps import AppConfig


class AccountsConfig(AppConfig):
    name = 'accounts'

    def ready(self):
        # Registers the failed-login counter (user_login_failed signal receiver).
        from . import backends  # noqa: F401
