from django.conf import settings
from django.db import models

MIN_OPTIONS = 2
MAX_OPTIONS = 5


class Poll(models.Model):
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="polls",
        verbose_name="yazar",
    )
    question = models.CharField("soru", max_length=200)
    created_at = models.DateTimeField("oluşturulma", auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "anket"
        verbose_name_plural = "anketler"
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return self.question

    def get_absolute_url(self):
        from django.urls import reverse

        return reverse("polls:detail", args=[self.pk])


class Option(models.Model):
    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="options", verbose_name="anket")
    text = models.CharField("seçenek", max_length=100)
    position = models.PositiveSmallIntegerField("sıra")

    class Meta:
        verbose_name = "seçenek"
        verbose_name_plural = "seçenekler"
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["poll", "position"], name="polls_option_unique_position"),
            models.CheckConstraint(
                condition=models.Q(position__lte=MAX_OPTIONS - 1), name="polls_option_position_range"
            ),
        ]

    def __str__(self):
        return self.text


class Vote(models.Model):
    """One vote. Anonymous votes have user=NULL; voter identity is never exposed publicly.

    No IP, user-agent or other tracking data is stored.
    """

    poll = models.ForeignKey(Poll, on_delete=models.CASCADE, related_name="votes", verbose_name="anket")
    option = models.ForeignKey(Option, on_delete=models.CASCADE, related_name="votes", verbose_name="seçenek")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="votes",
        verbose_name="kullanıcı",
    )
    created_at = models.DateTimeField("oluşturulma", auto_now_add=True)

    class Meta:
        verbose_name = "oy"
        verbose_name_plural = "oylar"
        constraints = [
            models.UniqueConstraint(
                fields=["poll", "user"],
                condition=models.Q(user__isnull=False),
                name="polls_vote_one_per_member",
            ),
        ]

    def __str__(self):
        return f"{self.poll_id} → {self.option_id}"
