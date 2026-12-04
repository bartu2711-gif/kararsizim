from django.db import models


class Counter(models.Model):
    """A short-lived request counter.

    `key` is an HMAC of the scope and the client identifier (e.g. an IP address), keyed with
    SECRET_KEY: the raw IP is never stored. Rows are deleted as soon as they expire.
    """

    key = models.CharField(max_length=64, unique=True)
    count = models.PositiveIntegerField(default=0)
    expires_at = models.DateTimeField(db_index=True)

    class Meta:
        verbose_name = "hız sınırı sayacı"
        verbose_name_plural = "hız sınırı sayaçları"

    def __str__(self):
        return f"{self.count} (→ {self.expires_at:%H:%M})"
