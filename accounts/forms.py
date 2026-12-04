from django import forms
from django.contrib.auth.forms import AuthenticationForm, BaseUserCreationForm

from .backends import LOGIN_BLOCKED_MESSAGE, login_blocked
from .models import User


class RegisterForm(BaseUserCreationForm):
    """Sign-up form: email, username, password, password confirmation."""

    class Meta:
        model = User
        fields = ("email", "username")
        labels = {"email": "E-posta", "username": "Kullanıcı adı"}
        help_texts = {"username": "3–20 karakter; harf (a-z), rakam ve alt çizgi."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs.update({"autocomplete": "email", "autofocus": True})
        self.fields["username"].widget.attrs.update({"autocomplete": "username"})
        self.fields["password1"].label = "Parola"
        self.fields["password2"].label = "Parola (tekrar)"
        self.fields["password2"].help_text = ""

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Bu e-posta zaten kayıtlı.")
        return email

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError("Bu kullanıcı adı zaten alınmış.")
        return username


class LoginForm(AuthenticationForm):
    """Login with email + password. The `username` field holds the email (USERNAME_FIELD)."""

    error_messages = {
        "invalid_login": "E-posta veya parola hatalı.",
        "inactive": "Bu hesap devre dışı.",
    }

    def __init__(self, request=None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        self.fields["username"].label = "E-posta"
        self.fields["username"].widget = forms.EmailInput(
            attrs={"autocomplete": "email", "autofocus": True}
        )
        self.fields["password"].label = "Parola"

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()

    def clean(self):
        # Show a clear message instead of "wrong password" while the login rate limit is reached.
        if self.request is not None and login_blocked(self.request, self.cleaned_data.get("username")):
            raise forms.ValidationError(LOGIN_BLOCKED_MESSAGE, code="rate_limited")
        return super().clean()
