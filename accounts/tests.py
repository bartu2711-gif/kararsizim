from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

PASSWORD = "Gizli-Parola-123"


def register_data(email="ali@example.com", username="Ali", password=PASSWORD):
    return {"email": email, "username": username, "password1": password, "password2": password}


class RegisterTests(TestCase):
    url = reverse("accounts:register")

    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(self.url, register_data())
        self.assertRedirects(response, "/")
        user = User.objects.get()
        self.assertEqual(user.username, "Ali")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_email_is_normalized_to_lowercase(self):
        self.client.post(self.url, register_data(email="  Ali@Example.COM "))
        self.assertEqual(User.objects.get().email, "ali@example.com")

    def test_duplicate_username_is_case_insensitive(self):
        self.client.post(self.url, register_data(email="a1@example.com", username="Ali"))
        self.client.logout()
        response = self.client.post(self.url, register_data(email="a2@example.com", username="ali"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bu kullanıcı adı zaten alınmış.")
        self.assertEqual(User.objects.count(), 1)

    def test_duplicate_email_is_case_insensitive(self):
        self.client.post(self.url, register_data(email="ali@example.com", username="ali1"))
        self.client.logout()
        response = self.client.post(self.url, register_data(email="ALI@example.com", username="ali2"))
        self.assertContains(response, "Bu e-posta zaten kayıtlı.")
        self.assertEqual(User.objects.count(), 1)

    def test_invalid_usernames_are_rejected(self):
        for username in ["ab", "a" * 21, "ali-veli", "ali veli", "çağrı", "ali!"]:
            with self.subTest(username=username):
                response = self.client.post(self.url, register_data(username=username))
                self.assertEqual(response.status_code, 200)
                self.assertIn("username", response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_valid_username_characters_are_accepted(self):
        response = self.client.post(self.url, register_data(username="Ali_Veli_42"))
        self.assertRedirects(response, "/")

    def test_password_mismatch_and_weak_password_are_rejected(self):
        data = register_data()
        data["password2"] = "baska-parola-999"
        response = self.client.post(self.url, data)
        self.assertIn("password2", response.context["form"].errors)
        response = self.client.post(self.url, register_data(password="1234"))
        self.assertIn("password2", response.context["form"].errors)
        self.assertFalse(User.objects.exists())

    def test_register_respects_safe_next_only(self):
        response = self.client.post(self.url + "?next=/polls/new/", register_data())
        self.assertRedirects(response, "/polls/new/", fetch_redirect_response=False)
        self.client.logout()
        response = self.client.post(
            self.url + "?next=https://evil.example/", register_data(email="b@example.com", username="bob")
        )
        self.assertRedirects(response, "/")


class LoginLogoutTests(TestCase):
    login_url = reverse("accounts:login")

    def setUp(self):
        self.user = User.objects.create_user(email="ali@example.com", username="Ali", password=PASSWORD)

    def test_login_with_email_case_insensitive(self):
        response = self.client.post(self.login_url, {"username": "ALI@example.com", "password": PASSWORD})
        self.assertRedirects(response, "/")
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_wrong_password_shows_turkish_error(self):
        response = self.client.post(self.login_url, {"username": "ali@example.com", "password": "yanlis"})
        self.assertContains(response, "E-posta veya parola hatalı.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_login_redirects_to_safe_next(self):
        response = self.client.post(
            self.login_url + "?next=/polls/new/", {"username": "ali@example.com", "password": PASSWORD}
        )
        self.assertRedirects(response, "/polls/new/", fetch_redirect_response=False)

    def test_login_ignores_unsafe_next(self):
        response = self.client.post(
            self.login_url, {"username": "ali@example.com", "password": PASSWORD, "next": "https://evil.example/"}
        )
        self.assertRedirects(response, "/")

    def test_navbar_states_and_logout(self):
        self.client.force_login(self.user)
        response = self.client.get("/")
        self.assertContains(response, "@Ali")
        self.assertContains(response, "Çıkış")
        self.assertNotContains(response, "ali@example.com")

        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, "/")
        response = self.client.get("/")
        self.assertContains(response, "Giriş yap")
        self.assertContains(response, "Kayıt ol")
        self.assertNotContains(response, "@Ali")

    def test_logout_rejects_get(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 405)


class UserModelTests(TestCase):
    def test_str_returns_username_not_email(self):
        user = User.objects.create_user(email="ali@example.com", username="Ali", password=PASSWORD)
        self.assertEqual(str(user), "Ali")


class AdminTests(TestCase):
    def test_admin_user_list_does_not_show_email(self):
        admin = User.objects.create_superuser(email="admin@example.com", username="admin", password=PASSWORD)
        User.objects.create_user(email="gizli@example.com", username="veli", password=PASSWORD)
        self.client.force_login(admin)
        response = self.client.get(reverse("admin:accounts_user_changelist"))
        self.assertContains(response, "veli")
        self.assertNotContains(response, "gizli@example.com")
