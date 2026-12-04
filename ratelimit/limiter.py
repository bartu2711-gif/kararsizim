"""Database-backed rate limiting that never stores raw IP addresses.

Serverless instances don't share memory, so counters live in Postgres. Each counter is keyed by
HMAC(SECRET_KEY, scope + identifier) and kept only for its time window; expired rows are deleted
on every check.
"""

from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import Counter


def client_ip(request):
    """The client's IP. On Vercel these headers are set by the platform and can't be spoofed."""
    for header in ("x-vercel-forwarded-for", "x-forwarded-for", "x-real-ip"):
        value = request.headers.get(header, "")
        if value:
            return value.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


def _key(scope, identifier):
    return salted_hmac("ratelimit", f"{scope}|{identifier}", algorithm="sha256").hexdigest()


def _purge_expired(now):
    Counter.objects.filter(expires_at__lte=now).delete()


def is_limited(scope, identifier, limit):
    """True if the counter for (scope, identifier) has already reached `limit`."""
    now = timezone.now()
    _purge_expired(now)
    return Counter.objects.filter(
        key=_key(scope, identifier), expires_at__gt=now, count__gte=limit
    ).exists()


def increment(scope, identifier, window_seconds):
    """Count one event for (scope, identifier); a new window starts if none is active."""
    now = timezone.now()
    key = _key(scope, identifier)
    if Counter.objects.filter(key=key, expires_at__gt=now).update(count=F("count") + 1):
        return
    try:
        with transaction.atomic():
            Counter.objects.filter(key=key).delete()  # expired leftover, if any
            Counter.objects.create(key=key, count=1, expires_at=now + timedelta(seconds=window_seconds))
    except IntegrityError:
        # Another request created the row at the same moment.
        Counter.objects.filter(key=key, expires_at__gt=now).update(count=F("count") + 1)


def hit(scope, identifier, limit, window_seconds):
    """Check and count in one step. Returns True if allowed, False if the limit is reached."""
    if is_limited(scope, identifier, limit):
        return False
    increment(scope, identifier, window_seconds)
    return True
