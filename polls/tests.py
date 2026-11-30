from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from . import services
from .models import Option, Poll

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
