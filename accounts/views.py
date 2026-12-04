from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

from ratelimit.limiter import client_ip, increment, is_limited

from .forms import LoginForm, RegisterForm

REGISTER_BLOCKED_MESSAGE = "Bu bağlantıdan çok fazla hesap oluşturuldu. Lütfen daha sonra tekrar dene."


def _safe_next(request):
    next_url = request.POST.get("next") or request.GET.get("next") or ""
    if url_has_allowed_host_and_scheme(
        next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return next_url
    return ""


def register(request):
    if request.user.is_authenticated:
        return redirect(settings.LOGIN_REDIRECT_URL)

    if request.method == "POST":
        form = RegisterForm(request.POST)
        limit, window = settings.RATE_LIMITS["register"]
        ip = client_ip(request)
        if is_limited("register", ip, limit):
            form.add_error(None, REGISTER_BLOCKED_MESSAGE)
        elif form.is_valid():
            user = form.save()
            increment("register", ip, window)
            login(request, user, backend="accounts.backends.RateLimitedModelBackend")
            return redirect(_safe_next(request) or settings.LOGIN_REDIRECT_URL)
    else:
        form = RegisterForm()

    return render(request, "accounts/register.html", {"form": form, "next": _safe_next(request)})


class SignInView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class SignOutView(LogoutView):
    """Logout is POST-only (Django's LogoutView rejects GET)."""
