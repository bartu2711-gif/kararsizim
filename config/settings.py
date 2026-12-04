"""Django settings for the project.

All secrets and environment-specific values come from environment variables.
For local development they are loaded from a `.env` file (see `.env.example`).
"""

import os
import sys
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name, default=""):
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "")
DEBUG = env_bool("DJANGO_DEBUG", False)

if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "insecure-local-dev-key"
    else:
        raise RuntimeError("DJANGO_SECRET_KEY ortam değişkeni tanımlı değil.")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,.vercel.app")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "https://*.vercel.app")

SITE_NAME = os.environ.get("SITE_NAME", "Kararsizim")


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "polls",
    "ratelimit",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "config.context_processors.site",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"


# Database: Supabase Postgres only (no SQLite — serverless filesystem is not persistent).
# Runtime uses the transaction pooler (port 6543). `migrate` uses DIRECT_DATABASE_URL
# (direct or session pooler) when it is set, because DDL is safer outside transaction mode.
# `test` uses it too: it creates and drops a temporary test database.
_database_url = os.environ.get("DATABASE_URL", "")
_direct_url = os.environ.get("DIRECT_DATABASE_URL", "")
if len(sys.argv) > 1 and sys.argv[1] in {"migrate", "test"} and _direct_url:
    _database_url = _direct_url

if not _database_url:
    raise RuntimeError("DATABASE_URL ortam değişkeni tanımlı değil.")

DATABASES = {
    "default": dj_database_url.parse(_database_url, conn_max_age=0, ssl_require=True),
}
# Required for Supabase transaction pooler (pgbouncer-style transaction mode).
DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True


AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Blocks login attempts (site and admin) once the rate limit below is reached.
AUTHENTICATION_BACKENDS = ["accounts.backends.RateLimitedModelBackend"]

# Rate limits: (max events, window in seconds). Counters are keyed by an HMAC of the client IP
# (never the raw IP) and deleted when the window ends. See ratelimit/limiter.py.
RATE_LIMITS = {
    "vote": (5, 60 * 60),  # votes per IP per poll
    "login_ip": (10, 15 * 60),  # failed logins per IP
    "login_account": (20, 60 * 60),  # failed logins per account (email), from any IP
    "register": (5, 60 * 60),  # new accounts per IP
}

LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"


LANGUAGE_CODE = "tr"
TIME_ZONE = "Europe/Istanbul"
USE_I18N = True
USE_TZ = True


STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
if len(sys.argv) > 1 and sys.argv[1] == "test":
    # Tests run with DEBUG=False; don't require a collectstatic manifest.
    STORAGES["staticfiles"] = {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

TEST_RUNNER = "config.test_runner.SupabaseTestRunner"


# Production security (DEBUG=False).
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # JS reads the token from the page's hidden input, never from the cookie.
    CSRF_COOKIE_HTTPONLY = True
    # Vercel also sends HSTS; set it here so the app is safe behind any proxy.
    SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
