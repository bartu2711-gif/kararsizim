import json
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from polls import services
from polls.models import Vote

from . import limiter
from .models import Counter

User = get_user_model()
PASSWORD = "Gizli-Parola-123"

SMALL_LIMITS = {
    "vote": (2, 3600),
    "login_ip": (3, 900),
    "login_account": (5, 3600),
    "register": (2, 3600),
}


def make_user(username="ali"):
    return User.objects.create_user(email=f"{username}@example.com", username=username, password=PASSWORD)


class LimiterTests(TestCase):
    def test_hit_allows_up_to_limit(self):
        self.assertTrue(limiter.hit("t", "x", 2, 60))
        self.assertTrue(limiter.hit("t", "x", 2, 60))
        self.assertFalse(limiter.hit("t", "x", 2, 60))
        self.assertTrue(limiter.hit("t", "other", 2, 60))

    def test_raw_identifier_is_never_stored(self):
        limiter.hit("vote", "203.0.113.7|1", 5, 60)
        counter = Counter.objects.get()
        self.assertNotIn("203.0.113.7", counter.key)
        self.assertEqual(len(counter.key), 64)

    def test_expired_counters_are_deleted_and_window_restarts(self):
        limiter.hit("t", "x", 1, 60)
        self.assertFalse(limiter.hit("t", "x", 1, 60))
        Counter.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertTrue(limiter.hit("t", "x", 1, 60))
        self.assertEqual(Counter.objects.count(), 1)

    def test_client_ip_prefers_vercel_header(self):
        class Req:
            headers = {"x-vercel-forwarded-for": "198.51.100.1, 10.0.0.1"}
            META = {"REMOTE_ADDR": "127.0.0.1"}

        self.assertEqual(limiter.client_ip(Req), "198.51.100.1")


@override_settings(RATE_LIMITS=SMALL_LIMITS)
class VoteLimitTests(TestCase):
    def setUp(self):
        self.poll = services.create_poll(make_user(), "Hız sınırı sorusu", ["A", "B"])
        self.option = self.poll.options.first()
        self.url = reverse("polls:vote", args=[self.poll.pk])

    def vote(self, url=None, option_id=None, ip="203.0.113.7"):
        return self.client.post(
            url or self.url,
            data=json.dumps({"option_id": option_id or self.option.pk}),
            content_type="application/json",
            headers={"x-vercel-forwarded-for": ip},
        )

    def test_same_ip_is_limited_per_poll(self):
        self.assertEqual(self.vote().status_code, 200)
        self.assertEqual(self.vote().status_code, 200)
        response = self.vote()
        self.assertEqual(response.status_code, 429)
        self.assertEqual(set(response.json()), {"error"})
        self.assertEqual(Vote.objects.count(), 2)

    def test_other_ip_and_other_poll_are_not_affected(self):
        self.vote()
        self.vote()
        self.assertEqual(self.vote(ip="198.51.100.9").status_code, 200)
        other = services.create_poll(make_user("veli"), "Başka bir soru", ["X", "Y"])
        response = self.vote(url=reverse("polls:vote", args=[other.pk]), option_id=other.options.first().pk)
        self.assertEqual(response.status_code, 200)

    def test_no_raw_ip_in_database(self):
        self.vote(ip="203.0.113.77")
        for counter in Counter.objects.all():
            self.assertNotIn("203.0.113.77", counter.key)


@override_settings(RATE_LIMITS=SMALL_LIMITS)
class LoginLimitTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.url = reverse("accounts:login")

    def login(self, password, ip="203.0.113.7", email="ali@example.com"):
        return self.client.post(
            self.url, {"username": email, "password": password}, headers={"x-vercel-forwarded-for": ip}
        )

    def test_blocks_after_failed_attempts_even_with_correct_password(self):
        for _ in range(3):
            self.assertContains(self.login("yanlis"), "E-posta veya parola hatalı.")
        response = self.login(PASSWORD)
        self.assertContains(response, "Çok fazla hatalı giriş denemesi")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_other_ip_can_still_log_in(self):
        for _ in range(3):
            self.login("yanlis")
        self.assertRedirects(self.login(PASSWORD, ip="198.51.100.9"), "/")

    def test_account_limit_applies_across_ips(self):
        for i in range(5):
            self.login("yanlis", ip=f"198.51.100.{i}")
        response = self.login(PASSWORD, ip="192.0.2.50")
        self.assertContains(response, "Çok fazla hatalı giriş denemesi")

    def test_admin_login_is_limited_too(self):
        User.objects.create_superuser(email="mod@example.com", username="moderator", password=PASSWORD)
        admin_login = reverse("admin:login")
        data = {"username": "mod@example.com", "password": "yanlis", "next": "/admin/"}
        for _ in range(3):
            self.client.post(admin_login, data, headers={"x-vercel-forwarded-for": "203.0.113.7"})
        data["password"] = PASSWORD
        response = self.client.post(admin_login, data, headers={"x-vercel-forwarded-for": "203.0.113.7"})
        self.assertEqual(response.status_code, 200)  # login form shown again, not a redirect
        self.assertNotIn("_auth_user_id", self.client.session)


@override_settings(RATE_LIMITS=SMALL_LIMITS)
class RegisterLimitTests(TestCase):
    def register(self, n, ip="203.0.113.7"):
        return self.client.post(
            reverse("accounts:register"),
            {"email": f"u{n}@example.com", "username": f"user{n}", "password1": PASSWORD, "password2": PASSWORD},
            headers={"x-vercel-forwarded-for": ip},
        )

    def test_limits_new_accounts_per_ip(self):
        for n in range(2):
            self.assertEqual(self.register(n).status_code, 302)
            self.client.logout()
        response = self.register(99)
        self.assertContains(response, "çok fazla hesap oluşturuldu")
        self.assertEqual(User.objects.count(), 2)
        self.assertEqual(self.register(100, ip="198.51.100.9").status_code, 302)
