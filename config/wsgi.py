"""WSGI entrypoint. Vercel's Django preset loads `application`; `app` is kept as an alias."""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
app = application
