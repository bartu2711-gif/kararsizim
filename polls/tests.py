import json

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import Client, TestCase
from django.urls import reverse

from . import services
from .models import Option, Poll, Vote

User = get_user_model()


def make_user(username="ali", email=None):
    return User.objects.create_user(
        email=email or f"{username}@example.com", username=username, password="Gizli-Parola-123"
    )


class CreatePollServiceTests(TestCase):
    def setUp(self):
        self.user = make_user()

    def test_creates_poll_with_ordered_options(self):
        poll = services.create_poll(self.user, "  Sinema mı tiyatro mu?  ", ["Sinema", " Tiyatro ", ""])
        self.assertEqual(poll.question, "Sinema mı tiyatro mu?")
        self.assertEqual(
            list(poll.options.values_list("position", "text")), [(0, "Sinema"), (1, "Tiyatro")]
        )

    def test_option_count_limits(self):
        for options in (["Tek"], ["1", "2", "3", "4", "5", "6"], ["", "  ", "Tek"]):
            with self.subTest(options=options), self.assertRaises(ValidationError):
                services.create_poll(self.user, "Geçerli bir soru", options)
        services.create_poll(self.user, "Geçerli bir soru", ["1", "2", "3", "4", "5"])
        self.assertEqual(Poll.objects.count(), 1)

    def test_duplicate_options_are_rejected_case_insensitively(self):
        with self.assertRaises(ValidationError):
            services.create_poll(self.user, "Geçerli bir soru", ["Sinema", "sinema"])
        self.assertFalse(Poll.objects.exists())

    def test_question_and_option_lengths(self):
        with self.assertRaises(ValidationError):
            services.create_poll(self.user, "Kısa", ["A", "B"])
        with self.assertRaises(ValidationError):
            services.create_poll(self.user, "x" * 201, ["A", "B"])
        with self.assertRaises(ValidationError):
            services.create_poll(self.user, "Geçerli bir soru", ["A", "b" * 101])
        self.assertFalse(Poll.objects.exists())


class CreatePollViewTests(TestCase):
    url = reverse("polls:create")

    def setUp(self):
        self.user = make_user()

    def post(self, question, options):
        return self.client.post(self.url, {"question": question, "options": options})

    def test_visitor_is_redirected_to_login_with_next(self):
        response = self.client.get(self.url)
        self.assertRedirects(response, "/accounts/login/?next=/polls/new/")
        response = self.post("Ziyaretçi sorusu", ["A", "B"])
        self.assertRedirects(response, "/accounts/login/?next=/polls/new/")
        self.assertFalse(Poll.objects.exists())

    def test_login_then_returns_to_create_form(self):
        response = self.client.post(
            "/accounts/login/?next=/polls/new/",
            {"username": "ali@example.com", "password": "Gizli-Parola-123"},
        )
        self.assertRedirects(response, "/polls/new/")

    def test_member_creates_poll(self):
        self.client.force_login(self.user)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode().count('name="options"'), 2)

        response = self.post("Bugün ne yapsam?", ["Sinema", "Tiyatro", "Evde dizi"])
        poll = Poll.objects.get()
        self.assertRedirects(response, reverse("polls:detail", args=[poll.pk]))
        self.assertEqual(poll.author, self.user)
        self.assertEqual(poll.options.count(), 3)

    def test_one_or_six_options_rejected_on_server(self):
        self.client.force_login(self.user)
        response = self.post("Tek seçenekli soru", ["Sadece bu"])
        self.assertContains(response, "En az 2 seçenek girmelisin.")
        response = self.post("Altı seçenekli soru", ["1", "2", "3", "4", "5", "6"])
        self.assertContains(response, "En fazla 5 seçenek ekleyebilirsin.")
        self.assertFalse(Poll.objects.exists())
        self.assertFalse(Option.objects.exists())

    def test_duplicate_option_rejected_and_values_kept(self):
        self.client.force_login(self.user)
        response = self.post("Tekrar eden seçenek", ["Sinema", "SİNEMA", "sinema"])
        self.assertContains(response, "birden fazla kez yazılmış")
        self.assertContains(response, 'value="Sinema"')
        self.assertFalse(Poll.objects.exists())


class ListAndDetailTests(TestCase):
    def setUp(self):
        self.user = make_user(username="Yazar", email="gizli.yazar@example.com")
        self.poll = services.create_poll(self.user, "Sinema mı tiyatro mu?", ["Sinema", "Tiyatro"])

    def test_visitor_sees_list_without_email(self):
        response = self.client.get("/")
        self.assertContains(response, "Sinema mı tiyatro mu?")
        self.assertContains(response, "@Yazar")
        self.assertContains(response, "Tiyatro")
        self.assertContains(response, "Anket oluşturmak için üye ol")
        self.assertNotContains(response, "gizli.yazar@example.com")

    def test_visitor_sees_detail_without_email(self):
        response = self.client.get(reverse("polls:detail", args=[self.poll.pk]))
        self.assertContains(response, "Sinema mı tiyatro mu?")
        self.assertContains(response, "@Yazar")
        self.assertNotContains(response, "gizli.yazar@example.com")

    def test_detail_404(self):
        self.assertEqual(self.client.get("/polls/999999/").status_code, 404)

    def test_member_does_not_see_signup_cta(self):
        self.client.force_login(self.user)
        self.assertNotContains(self.client.get("/"), "Anket oluşturmak için üye ol")

    def test_newest_first_and_pagination(self):
        for i in range(16):
            services.create_poll(self.user, f"Soru numarası {i}", ["A", "B"])
        response = self.client.get("/?sort=new")
        page = response.context["page"]
        self.assertEqual(len(page), 15)
        self.assertEqual(page[0].question, "Soru numarası 15")
        response = self.client.get("/?page=2")
        self.assertEqual(len(response.context["page"]), 2)

    def test_unknown_sort_falls_back_to_new(self):
        response = self.client.get("/?sort=bogus")
        self.assertEqual(response.context["sort"], "new")
        self.assertEqual(self.client.get("/?sort=popular").status_code, 200)


class VoteTests(TestCase):
    def setUp(self):
        self.author = make_user(username="Yazar", email="yazar.gizli@example.com")
        self.voter = make_user(username="Secmen", email="secmen.gizli@example.com")
        self.poll = services.create_poll(self.author, "Sinema mı tiyatro mu?", ["Sinema", "Tiyatro"])
        self.sinema, self.tiyatro = self.poll.options.order_by("position")
        self.url = reverse("polls:vote", args=[self.poll.pk])

    def vote(self, option_id, client=None, url=None):
        return (client or self.client).post(
            url or self.url, data=json.dumps({"option_id": option_id}), content_type="application/json"
        )

    def test_anonymous_vote_is_stored_without_user(self):
        response = self.vote(self.sinema.pk)
        self.assertEqual(response.status_code, 200)
        vote = Vote.objects.get()
        self.assertIsNone(vote.user)
        self.assertEqual(vote.option, self.sinema)

    def test_anonymous_vote_creates_no_session(self):
        response = self.vote(self.sinema.pk)
        self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)

    def test_response_format(self):
        self.vote(self.tiyatro.pk)
        data = self.vote(self.sinema.pk).json()
        self.assertEqual(
            data,
            {
                "poll_id": self.poll.pk,
                "total_votes": 2,
                "chosen_option_id": self.sinema.pk,
                "options": [
                    {"id": self.sinema.pk, "text": "Sinema", "votes": 1, "percent": 50},
                    {"id": self.tiyatro.pk, "text": "Tiyatro", "votes": 1, "percent": 50},
                ],
            },
        )

    def test_response_contains_no_identity(self):
        self.client.force_login(self.voter)
        body = self.vote(self.sinema.pk).content.decode()
        for secret in ("secmen.gizli@example.com", "Secmen", "yazar.gizli@example.com", "user", "email"):
            self.assertNotIn(secret, body)

    def test_member_second_vote_gets_409(self):
        self.client.force_login(self.voter)
        self.assertEqual(self.vote(self.sinema.pk).status_code, 200)
        response = self.vote(self.tiyatro.pk)
        self.assertEqual(response.status_code, 409)
        self.assertEqual(set(response.json()), {"error"})
        self.assertEqual(Vote.objects.count(), 1)

    def test_option_from_another_poll_is_rejected(self):
        other = services.create_poll(self.author, "Başka bir soru", ["Çay", "Kahve"])
        response = self.vote(other.options.first().pk)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(set(response.json()), {"error"})
        self.assertFalse(Vote.objects.exists())

    def test_bad_requests(self):
        self.assertEqual(self.vote("abc").status_code, 400)
        self.assertEqual(self.vote(None).status_code, 400)
        response = self.client.post(self.url, data="{bozuk", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        response = self.vote(self.sinema.pk, url=reverse("polls:vote", args=[999999]))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Anket bulunamadı."})
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_vote_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(self.vote(self.sinema.pk, client=client).status_code, 403)
        client.get(reverse("polls:detail", args=[self.poll.pk]))
        token = client.cookies["csrftoken"].value
        response = client.post(
            self.url,
            data=json.dumps({"option_id": self.sinema.pk}),
            content_type="application/json",
            headers={"X-CSRFToken": token},
        )
        self.assertEqual(response.status_code, 200)

    def test_zero_votes_and_rounding(self):
        results = services.get_results(self.poll)
        self.assertEqual(results["total_votes"], 0)
        self.assertEqual([o["percent"] for o in results["options"]], [0, 0])

        poll = services.create_poll(self.author, "Üç seçenekli soru", ["A", "B", "C"])
        for option in poll.options.all():
            services.cast_vote(poll, option.pk, None)
        percents = [o["percent"] for o in services.get_results(poll)["options"]]
        self.assertEqual(percents, [33, 33, 33])
        self.assertLessEqual(abs(sum(percents) - 100), 1)

    def test_member_who_voted_sees_results_on_detail(self):
        self.client.force_login(self.voter)
        self.vote(self.tiyatro.pk)
        response = self.client.get(reverse("polls:detail", args=[self.poll.pk]))
        self.assertEqual(response.context["chosen_option_id"], self.tiyatro.pk)
        self.assertContains(response, "Senin oyun")
        self.assertNotContains(response, "secmen.gizli@example.com")

    def test_list_shows_totals_and_popular_sort(self):
        quiet = services.create_poll(self.author, "Sessiz anket", ["A", "B"])
        for _ in range(3):
            services.cast_vote(self.poll, self.sinema.pk, None)
        response = self.client.get("/?sort=popular")
        page = list(response.context["page"])
        self.assertEqual(page[0], self.poll)
        self.assertEqual(page[0].total_votes, 3)
        self.assertContains(response, "3 oy")
        page = list(self.client.get("/?sort=new").context["page"])
        self.assertEqual(page[0], quiet)


class DeleteAndModerationTests(TestCase):
    def setUp(self):
        self.owner = make_user(username="Sahip")
        self.other = make_user(username="Baskasi")
        self.poll = services.create_poll(self.owner, "Silinecek anket mi?", ["Evet", "Hayır"])
        services.cast_vote(self.poll, self.poll.options.first().pk, None)
        self.url = reverse("polls:delete", args=[self.poll.pk])

    def test_owner_sees_button_and_deletes_poll_with_votes(self):
        self.client.force_login(self.owner)
        self.assertContains(self.client.get(self.poll.get_absolute_url()), "Anketi sil")
        response = self.client.post(self.url)
        self.assertRedirects(response, "/")
        self.assertFalse(Poll.objects.exists())
        self.assertFalse(Vote.objects.exists())

    def test_other_user_cannot_delete(self):
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(self.poll.get_absolute_url()), "Anketi sil")
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 403)
        self.assertContains(response, "Bu işlemi yapamazsın", status_code=403)
        self.assertTrue(Poll.objects.exists())

    def test_visitor_cannot_delete(self):
        self.assertNotContains(self.client.get(self.poll.get_absolute_url()), "Anketi sil")
        response = self.client.post(self.url)
        self.assertRedirects(response, f"/accounts/login/?next={self.url}", fetch_redirect_response=False)
        self.assertTrue(Poll.objects.exists())

    def test_delete_requires_post(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertTrue(Poll.objects.exists())

    def test_superuser_can_delete_any_poll_in_admin(self):
        admin = User.objects.create_superuser(email="mod@example.com", username="moderator", password="Gizli-Parola-123")
        self.client.force_login(admin)
        delete_url = reverse("admin:polls_poll_delete", args=[self.poll.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        response = self.client.post(delete_url, {"post": "yes"})
        self.assertRedirects(response, reverse("admin:polls_poll_changelist"))
        self.assertFalse(Poll.objects.exists())


class ErrorPagesAndPrivacyTests(TestCase):
    def test_404_page_is_turkish(self):
        response = self.client.get("/olmayan-sayfa/")
        self.assertContains(response, "Sayfa bulunamadı", status_code=404)

    def test_visitor_browsing_creates_no_session(self):
        poll = services.create_poll(make_user(), "Oturum testi sorusu", ["A", "B"])
        for url in ("/", "/?sort=popular", poll.get_absolute_url(), "/accounts/login/", "/accounts/register/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn(settings.SESSION_COOKIE_NAME, response.cookies)

    def test_empty_state(self):
        self.assertContains(self.client.get("/"), "Henüz anket yok, ilk anketi sen aç.")


class ListCardResultsTests(TestCase):
    def test_cards_show_percentages_and_counts(self):
        poll = services.create_poll(make_user(), "Kartta sonuç var mı?", ["Evet", "Hayır"])
        evet, hayir = poll.options.order_by("position")
        for option in (evet, evet, evet, hayir):
            services.cast_vote(poll, option.pk, None)
        services.create_poll(make_user(username="bos"), "Oysuz anket", ["A", "B"])
        response = self.client.get("/")
        self.assertContains(response, "%75")
        self.assertContains(response, "%25")
        self.assertContains(response, "3 oy")
        self.assertContains(response, "4 oy")
        self.assertContains(response, "%0")
        self.assertContains(response, "Oy ver →")
