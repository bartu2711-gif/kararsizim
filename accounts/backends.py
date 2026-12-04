from django.conf import settings
from django.contrib.auth.backends import ModelBackend
from django.contrib.auth.signals import user_login_failed
from django.core.exceptions import PermissionDenied
from django.dispatch import receiver

from ratelimit.limiter import client_ip, increment, is_limited

LOGIN_BLOCKED_MESSAGE = "Çok fazla hatalı giriş denemesi yapıldı. Lütfen 15 dakika sonra tekrar dene."


def _account(username):
    return (username or "").strip().lower()


def login_blocked(request, username):
    """True if this IP, or this account from anywhere, has too many failed logins."""
    ip_limit, _ = settings.RATE_LIMITS["login_ip"]
    account_limit, _ = settings.RATE_LIMITS["login_account"]
    return is_limited("login_ip", client_ip(request), ip_limit) or is_limited(
        "login_account", _account(username), account_limit
    )


class RateLimitedModelBackend(ModelBackend):
    """ModelBackend that refuses to check passwords while the login rate limit is reached.

    Covers both the site's login form and the admin login.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        if request is not None and login_blocked(request, username):
            raise PermissionDenied
        return super().authenticate(request, username=username, password=password, **kwargs)


@receiver(user_login_failed)
def count_failed_login(sender, credentials, request=None, **kwargs):
    if request is None:
        return
    _, ip_window = settings.RATE_LIMITS["login_ip"]
    _, account_window = settings.RATE_LIMITS["login_account"]
    increment("login_ip", client_ip(request), ip_window)
    increment("login_account", _account(credentials.get("username")), account_window)
